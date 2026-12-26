"""Async QProcess task runner, rich colorized Output console, and clickable Problems panel."""

from __future__ import annotations

import html
import os
import re
import shutil
import subprocess
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from PySide6.QtCore import QObject, QProcess, QTimer, Qt, Signal
from PySide6.QtGui import QIcon, QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextBrowser,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .theme import ThemePalette

_GCC_DIAG_RE = re.compile(
    r"^(?P<file>(?:[A-Za-z]:[\\/])?[^:\r\n]+?\.(?:c|h|cpp|hpp|cc|S|s|asm)):(?P<line>\d+)(?::(?P<col>\d+))?:\s*"
    r"(?P<sev>fatal error|error|warning|note):\s*(?P<msg>.*)$"
)
_CMD_DIAG_RE = re.compile(r"^<command-line>:\s*(?P<sev>error|warning|note):\s*(?P<msg>.*)$")
_RAM_RE = re.compile(r"RAM:\s*\[[^\]]*\]\s*([\d.]+)%\s*\(used\s+(\d+)\s+bytes\s+from\s+(\d+)\s+bytes\)")
_FLASH_RE = re.compile(r"Flash:\s*\[[^\]]*\]\s*([\d.]+)%\s*\(used\s+(\d+)\s+bytes\s+from\s+(\d+)\s+bytes\)")


@dataclass
class TaskStep:
    program: str
    args: List[str]
    cwd: str
    label: str = ""
    minichlink_watchdog: bool = False


class TaskRunner(QObject):
    """Runs sequential CLI steps asynchronously with reliable tree-kill cancel and log parsing."""

    logLine = Signal(str, str)                                  # text, level (info/cmd/success/warning/error/dim)
    diagnosticFound = Signal(str, int, int, str, str)           # abs_file, line, col, severity, message
    memoryUsage = Signal(float, int, int, float, int, int)      # ram%, used, total, flash%, used, total
    taskStarted = Signal(str)
    taskFinished = Signal(bool, int, float, str)                # success, exit_code, elapsed_s, label

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self._proc: Optional[QProcess] = None
        self._steps: List[TaskStep] = []
        self._step_idx = 0
        self._task_label = ""
        self._task_cwd = ""
        self._start_time = 0.0
        self._buf = ""
        self._cancelled = False
        self._watchdog_forced_ok = False
        self._ram_data: Optional[Tuple[float, int, int]] = None
        self._flash_data: Optional[Tuple[float, int, int]] = None

        self._watchdog = QTimer(self)
        self._watchdog.setSingleShot(True)
        self._watchdog.timeout.connect(self._on_minichlink_watchdog)

    def is_running(self) -> bool:
        return self._proc is not None and self._proc.state() != QProcess.ProcessState.NotRunning

    def run_steps(self, label: str, steps: List[TaskStep], cwd: str = "") -> bool:
        if self.is_running() or not steps:
            return False
        self._steps = list(steps)
        self._step_idx = 0
        self._task_label = label
        self._task_cwd = cwd or steps[0].cwd
        self._start_time = time.monotonic()
        self._cancelled = False
        self._watchdog_forced_ok = False
        self._ram_data = None
        self._flash_data = None

        self.taskStarted.emit(label)
        self.logLine.emit(f"=== {label} ===", "header")
        self._launch_step()
        return True

    def _kill_process_tree(self, proc: QProcess) -> None:
        pid = proc.processId()
        if os.name == "nt" and pid > 0:
            try:
                subprocess.run(
                    ["taskkill", "/PID", str(pid), "/T", "/F"],
                    capture_output=True,
                    timeout=4,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
                return
            except Exception:
                pass
        elif os.name != "nt" and pid > 0 and shutil.which("pkill"):
            try:
                subprocess.run(["pkill", "-TERM", "-P", str(pid)], capture_output=True, timeout=2)
                proc.terminate()
                if not proc.waitForFinished(400):
                    subprocess.run(["pkill", "-KILL", "-P", str(pid)], capture_output=True, timeout=2)
                    proc.kill()
                return
            except Exception:
                pass
        proc.kill()

    def stop(self) -> None:
        if not self.is_running() or self._proc is None:
            return
        self._cancelled = True
        self._watchdog.stop()
        self.logLine.emit("Stopping running process...", "warning")
        self._kill_process_tree(self._proc)

    def _launch_step(self) -> None:
        step = self._steps[self._step_idx]
        self._buf = ""
        self._watchdog.stop()
        self._watchdog_forced_ok = False

        cmd_str = " ".join(f'"{a}"' if " " in a else a for a in [step.program, *step.args])
        if step.label:
            self.logLine.emit(f"[{step.label}] {cmd_str}", "cmd")
        else:
            self.logLine.emit(f"> {cmd_str}", "cmd")

        proc = QProcess(self)
        self._proc = proc
        proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        if step.cwd and os.path.isdir(step.cwd):
            proc.setWorkingDirectory(step.cwd)
        proc.readyReadStandardOutput.connect(self._on_output)
        proc.finished.connect(self._on_step_finished)
        proc.errorOccurred.connect(self._on_proc_error)
        proc.start(step.program, step.args)

    def _on_proc_error(self, err) -> None:
        if self._cancelled:
            return
        if err == QProcess.ProcessError.FailedToStart:
            step = self._steps[self._step_idx]
            self.logLine.emit(f"Failed to start: {step.program}", "error")
            self._finish(False, -1)

    def _on_minichlink_watchdog(self) -> None:
        if self._proc is not None and self._proc.state() != QProcess.ProcessState.NotRunning:
            self._watchdog_forced_ok = True
            self.logLine.emit(
                "Note: minichlink completed writing but hung on exit; terminated cleanly.",
                "warning",
            )
            self._kill_process_tree(self._proc)

    def _on_output(self) -> None:
        if self._proc is None:
            return
        raw = bytes(self._proc.readAllStandardOutput()).decode("utf-8", errors="replace")
        self._buf += raw.replace("\r\n", "\n").replace("\r", "\n")
        while "\n" in self._buf:
            line, self._buf = self._buf.split("\n", 1)
            self._process_line(line)

    def _process_line(self, line: str) -> None:
        step = self._steps[self._step_idx] if self._step_idx < len(self._steps) else None
        if step and step.minichlink_watchdog and "Image written." in line:
            self._watchdog.start(3000)

        # Memory usage detection
        mr = _RAM_RE.search(line)
        if mr:
            self._ram_data = (float(mr.group(1)), int(mr.group(2)), int(mr.group(3)))
        mf = _FLASH_RE.search(line)
        if mf:
            self._flash_data = (float(mf.group(1)), int(mf.group(2)), int(mf.group(3)))
        if self._ram_data and self._flash_data:
            self.memoryUsage.emit(*self._ram_data, *self._flash_data)

        # GCC diagnostic parsing
        mg = _GCC_DIAG_RE.match(line.strip())
        if mg:
            raw_file = mg.group("file").strip()
            abs_file = raw_file if os.path.isabs(raw_file) else os.path.normpath(
                os.path.join(step.cwd if step else self._task_cwd, raw_file)
            )
            line_no = int(mg.group("line"))
            col_no = int(mg.group("col") or 1)
            sev = mg.group("sev")
            msg = mg.group("msg").strip()
            if sev in ("error", "fatal error", "warning"):
                self.diagnosticFound.emit(abs_file, line_no, col_no, "error" if "error" in sev else "warning", msg)
            level = "error" if "error" in sev else ("warning" if sev == "warning" else "dim")
            self.logLine.emit(line, level)
            return

        mc = _CMD_DIAG_RE.match(line.strip())
        if mc:
            sev = mc.group("sev")
            if sev in ("error", "warning"):
                self.diagnosticFound.emit("<command-line>", 0, 0, sev, mc.group("msg").strip())
            self.logLine.emit(line, sev if sev in ("error", "warning") else "dim")
            return

        low = line.lower()
        if "[success]" in low or "erase done" in low or "image written" in low or "flash done" in low or "verify ok" in low:
            level = "success"
        elif "[failed]" in low or "[error]" in low or "error:" in low or "undefined reference" in low:
            level = "error"
        elif "[warn]" in low or "warning:" in low:
            level = "warning"
        elif line.startswith("Compiling ") or line.startswith("Linking ") or line.startswith("Archiving "):
            level = "dim"
        else:
            level = "info"
        self.logLine.emit(line, level)

    def _on_step_finished(self, exit_code: int, _exit_status) -> None:
        self._watchdog.stop()
        if self._buf.strip():
            self._process_line(self._buf)
            self._buf = ""

        if self._cancelled:
            self.logLine.emit("=== Cancelled by user ===", "warning")
            self._finish(False, exit_code)
            return

        ok = (exit_code == 0) or self._watchdog_forced_ok
        if not ok:
            self._finish(False, exit_code)
            return

        self._step_idx += 1
        if self._step_idx < len(self._steps):
            self._launch_step()
            return
        self._finish(True, 0)

    def _finish(self, success: bool, exit_code: int) -> None:
        elapsed = time.monotonic() - self._start_time
        self._proc = None
        if not self._cancelled:
            if success:
                self.logLine.emit(f"=== {self._task_label} succeeded in {elapsed:.2f}s ===", "success")
            else:
                self.logLine.emit(
                    f"=== {self._task_label} failed (exit code {exit_code}) in {elapsed:.2f}s ===",
                    "error",
                )
        self.taskFinished.emit(success, exit_code, elapsed, self._task_label)


class OutputPanel(QWidget):
    """Colorized build/flash output console with clickable file:line links."""

    linkClicked = Signal(str, int, int)  # filepath, line, col

    def __init__(self, palette: ThemePalette, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._palette = palette
        self._entries: List[Tuple[str, str]] = []
        self._max_entries = 5000

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        bar = QHBoxLayout()
        bar.setContentsMargins(8, 4, 8, 4)
        bar.setSpacing(6)
        self.lbl_status = QLabel("Ready")
        self.lbl_status.setStyleSheet(f"color: {palette.fg_muted}; font-size: 8.5pt;")
        btn_copy = QPushButton("Copy")
        btn_clear = QPushButton("Clear")
        for b in (btn_copy, btn_clear):
            b.setObjectName("panelBtn")
        bar.addWidget(self.lbl_status, 1)
        bar.addWidget(btn_copy)
        bar.addWidget(btn_clear)
        layout.addLayout(bar)

        self.console = QTextBrowser()
        self.console.setObjectName("outputConsole")
        self.console.setOpenLinks(False)
        self.console.setOpenExternalLinks(False)
        self.console.setStyleSheet('font-family: "Cascadia Code", "Consolas", "Courier New", monospace; font-size: 9.5pt;')
        self.console.anchorClicked.connect(self._on_anchor)
        layout.addWidget(self.console, 1)

        btn_clear.clicked.connect(self.clear)
        btn_copy.clicked.connect(lambda: QApplication.clipboard().setText(self.console.toPlainText()))

    def set_palette(self, palette: ThemePalette) -> None:
        self._palette = palette
        self.lbl_status.setStyleSheet(f"color: {palette.fg_muted}; font-size: 8.5pt;")
        self.console.clear()
        for text, level in self._entries:
            self._render_line(text, level)
        self._scroll_bottom_left()

    def clear(self) -> None:
        self._entries.clear()
        self.console.clear()

    def set_status(self, text: str) -> None:
        self.lbl_status.setText(text)

    def _scroll_bottom_left(self) -> None:
        cur = self.console.textCursor()
        cur.movePosition(QTextCursor.MoveOperation.End)
        self.console.setTextCursor(cur)
        self.console.verticalScrollBar().setValue(self.console.verticalScrollBar().maximum())
        self.console.horizontalScrollBar().setValue(0)

    def _render_line(self, text: str, level: str) -> None:
        p = self._palette
        color_map = {
            "info": p.fg_primary,
            "dim": p.fg_muted,
            "cmd": p.info,
            "header": p.syn_type,
            "success": p.success,
            "warning": p.warning,
            "error": p.error,
        }
        color = color_map.get(level, p.fg_primary)
        escaped = html.escape(text)
        weight = "600" if level in ("header", "success", "error") else "400"

        # Turn file:line:col into clickable rvlink:// anchors
        m = _GCC_DIAG_RE.match(text.strip())
        if m:
            f_path = m.group("file").strip()
            line_no = m.group("line")
            col_no = m.group("col") or "1"
            target = f"{f_path}:{line_no}:{col_no}"
            href = html.escape(f"rvlink://{f_path}|{line_no}|{col_no}", quote=True)
            link_html = f'<a href="{href}" style="color:{p.info}; text-decoration:underline;">{html.escape(target)}</a>'
            escaped = escaped.replace(html.escape(target), link_html, 1)

        line_html = (
            f'<div style="color:{color}; font-weight:{weight}; white-space:pre-wrap; '
            f'margin:0; padding:0;">{escaped}</div>'
        )
        self.console.append(line_html)

    def append_line(self, text: str, level: str = "info") -> None:
        self._entries.append((text, level))
        if len(self._entries) > self._max_entries:
            self._entries = self._entries[-self._max_entries:]
        self._render_line(text, level)
        self._scroll_bottom_left()

    def _on_anchor(self, url) -> None:
        raw = url.toString()
        if raw.startswith("rvlink://"):
            payload = raw[len("rvlink://"):]
            parts = payload.rsplit("|", 2)
            if len(parts) == 3:
                try:
                    self.linkClicked.emit(parts[0], int(parts[1]), int(parts[2]))
                except ValueError:
                    pass


class ProblemsPanel(QWidget):
    """Structured compiler error & warning list that jumps directly to source lines."""

    problemActivated = Signal(str, int, int)
    countChanged = Signal(int, int)  # errors, warnings

    def __init__(self, icons: Dict[str, QIcon], parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._icons = icons
        self._errors = 0
        self._warnings = 0

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        bar = QHBoxLayout()
        bar.setContentsMargins(8, 4, 8, 4)
        bar.setSpacing(6)
        self.lbl_summary = QLabel("0 errors, 0 warnings")
        btn_clear = QPushButton("Clear")
        btn_clear.setObjectName("panelBtn")
        btn_clear.clicked.connect(self.clear)
        bar.addWidget(self.lbl_summary, 1)
        bar.addWidget(btn_clear)
        layout.addLayout(bar)

        self.tree = QTreeWidget()
        self.tree.setColumnCount(3)
        self.tree.setHeaderLabels(["Message", "File", "Line:Col"])
        self.tree.setColumnWidth(0, 520)
        self.tree.setColumnWidth(1, 220)
        self.tree.setColumnWidth(2, 80)
        self.tree.setRootIsDecorated(False)
        self.tree.setUniformRowHeights(True)
        self.tree.itemDoubleClicked.connect(self._on_activated)
        layout.addWidget(self.tree, 1)

    def update_icons(self, icons: Dict[str, QIcon]) -> None:
        self._icons = icons

    def clear(self) -> None:
        self.tree.clear()
        self._errors = 0
        self._warnings = 0
        self.lbl_summary.setText("0 errors, 0 warnings")
        self.countChanged.emit(0, 0)

    def add_diagnostic(self, filepath: str, line: int, col: int, severity: str, message: str) -> None:
        if severity == "error":
            self._errors += 1
            icon = self._icons["error"]
        else:
            self._warnings += 1
            icon = self._icons["warning"]

        display_file = os.path.basename(filepath) if filepath != "<command-line>" else filepath
        loc = f"{line}:{col}" if line > 0 else "—"
        item = QTreeWidgetItem([message, display_file, loc])
        item.setIcon(0, icon)
        item.setData(0, Qt.ItemDataRole.UserRole, (filepath, line, col))
        item.setToolTip(0, message)
        item.setToolTip(1, filepath)
        self.tree.addTopLevelItem(item)
        self.lbl_summary.setText(f"{self._errors} errors, {self._warnings} warnings")
        self.countChanged.emit(self._errors, self._warnings)

    def _on_activated(self, item: QTreeWidgetItem, _col: int) -> None:
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if not data:
            return
        fp, line, col = data
        if fp != "<command-line>" and line > 0 and os.path.isfile(fp):
            self.problemActivated.emit(fp, line, col)

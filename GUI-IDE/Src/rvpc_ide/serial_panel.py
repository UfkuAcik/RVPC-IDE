"""Integrated UART Serial Monitor (pyserial) and SDI Debug Terminal (wlink/minichlink)."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from PySide6.QtCore import QProcess, QThread, Qt, Signal
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .tools import ToolPaths, list_serial_ports

_BAUD_RATES = [9600, 19200, 38400, 57600, 115200, 230400, 460800, 921600]


class _SerialReaderThread(QThread):
    dataReceived = Signal(str)
    errorOccurred = Signal(str)

    def __init__(self, ser, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._ser = ser
        self._running = True

    def stop(self) -> None:
        self._running = False

    def run(self) -> None:  # noqa: N802
        while self._running:
            try:
                waiting = self._ser.in_waiting
                chunk = self._ser.read(waiting if waiting > 0 else 1)
                if chunk:
                    self.dataReceived.emit(chunk.decode("utf-8", errors="replace"))
            except Exception as exc:
                if self._running:
                    self.errorOccurred.emit(str(exc))
                break


class SerialMonitorWidget(QWidget):
    """Non-blocking UART Serial Monitor with WCH-Link COM auto-detection and flash suspend hooks."""

    def __init__(self, initial_baud: int = 115200, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._ser = None
        self._reader: Optional[_SerialReaderThread] = None
        self._suspended_port = ""
        self._suspended_baud = initial_baud

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(6)

        bar = QHBoxLayout()
        bar.setSpacing(6)
        self.port_combo = QComboBox()
        self.port_combo.setMinimumWidth(220)
        self.btn_refresh = QPushButton("Refresh")
        self.btn_refresh.setFixedHeight(26)
        self.baud_combo = QComboBox()
        self.baud_combo.setFixedHeight(26)
        for b in _BAUD_RATES:
            self.baud_combo.addItem(str(b), b)
        idx = self.baud_combo.findData(initial_baud)
        if idx >= 0:
            self.baud_combo.setCurrentIndex(idx)

        self.btn_connect = QPushButton("Connect")
        self.btn_connect.setObjectName("primaryBtn")
        self.btn_connect.setFixedHeight(26)
        self.cb_autoscroll = QCheckBox("Auto-scroll")
        self.cb_autoscroll.setChecked(True)
        self.cb_timestamp = QCheckBox("Timestamps")
        self.btn_clear = QPushButton("Clear")
        self.btn_clear.setFixedHeight(26)

        bar.addWidget(QLabel("Port:"))
        bar.addWidget(self.port_combo, 1)
        bar.addWidget(self.btn_refresh)
        bar.addWidget(QLabel("Baud:"))
        bar.addWidget(self.baud_combo)
        bar.addWidget(self.btn_connect)
        bar.addWidget(self.cb_autoscroll)
        bar.addWidget(self.cb_timestamp)
        bar.addWidget(self.btn_clear)
        layout.addLayout(bar)

        self.console = QPlainTextEdit()
        self.console.setObjectName("serialConsole")
        self.console.setReadOnly(True)
        self.console.setMaximumBlockCount(5000)
        self.console.setStyleSheet('font-family: "Cascadia Code", "Consolas", "Courier New", monospace; font-size: 9.5pt;')
        layout.addWidget(self.console, 1)

        send_bar = QHBoxLayout()
        send_bar.setSpacing(6)
        self.send_input = QLineEdit()
        self.send_input.setPlaceholderText("Send data over UART...")
        self.eol_combo = QComboBox()
        self.eol_combo.addItem("NL (\\n)", "\n")
        self.eol_combo.addItem("CRLF (\\r\\n)", "\r\n")
        self.eol_combo.addItem("CR (\\r)", "\r")
        self.eol_combo.addItem("No Line Ending", "")
        self.btn_send = QPushButton("Send")
        self.btn_send.setFixedHeight(26)
        self.btn_send.setEnabled(False)
        send_bar.addWidget(self.send_input, 1)
        send_bar.addWidget(self.eol_combo)
        send_bar.addWidget(self.btn_send)
        layout.addLayout(send_bar)

        self.btn_refresh.clicked.connect(self.refresh_ports)
        self.btn_connect.clicked.connect(self.toggle_connection)
        self.btn_clear.clicked.connect(self.console.clear)
        self.btn_send.clicked.connect(self.send_data)
        self.send_input.returnPressed.connect(self.send_data)

        self.refresh_ports()

    def is_connected(self) -> bool:
        return self._ser is not None

    def current_baud(self) -> int:
        return int(self.baud_combo.currentData() or 115200)

    def refresh_ports(self) -> None:
        current = self.port_combo.currentData()
        self.port_combo.clear()
        ports = list_serial_ports()
        wch_idx = -1
        for i, (dev, label, is_wch) in enumerate(ports):
            self.port_combo.addItem(label, dev)
            if is_wch and wch_idx == -1:
                wch_idx = i
        if not ports:
            self.port_combo.addItem("No serial ports found", "")
            return
        if current:
            prev_idx = self.port_combo.findData(current)
            if prev_idx >= 0:
                self.port_combo.setCurrentIndex(prev_idx)
                return
        if wch_idx >= 0:
            self.port_combo.setCurrentIndex(wch_idx)

    def toggle_connection(self) -> None:
        if self._ser is not None:
            self.disconnect_port()
        else:
            port = self.port_combo.currentData()
            baud = self.current_baud()
            self.connect_port(port, baud)

    def connect_port(self, port: str, baud: int) -> bool:
        if not port:
            QMessageBox.information(self, "Serial Monitor", "Select a valid serial port first.")
            return False
        try:
            import serial

            ser = serial.Serial(port=port, baudrate=baud, timeout=0.15)
        except Exception as exc:
            QMessageBox.critical(self, "Serial Error", f"Could not open {port}:\n{exc}")
            return False

        self._ser = ser
        self._reader = _SerialReaderThread(ser, self)
        self._reader.dataReceived.connect(self._append_text)
        self._reader.errorOccurred.connect(self._on_serial_error)
        self._reader.start()

        self.btn_connect.setText("Disconnect")
        self.btn_connect.setObjectName("dangerBtn")
        self.btn_connect.style().unpolish(self.btn_connect)
        self.btn_connect.style().polish(self.btn_connect)
        self.port_combo.setEnabled(False)
        self.baud_combo.setEnabled(False)
        self.btn_send.setEnabled(True)
        self._append_text(f"--- Connected to {port} @ {baud} baud ---\n")
        return True

    def disconnect_port(self) -> None:
        if self._reader is not None:
            self._reader.stop()
            self._reader.wait(500)
            self._reader = None
        if self._ser is not None:
            port = self._ser.port
            try:
                self._ser.close()
            except Exception:
                pass
            self._ser = None
            self._append_text(f"\n--- Disconnected from {port} ---\n")
        self.btn_connect.setText("Connect")
        self.btn_connect.setObjectName("primaryBtn")
        self.btn_connect.style().unpolish(self.btn_connect)
        self.btn_connect.style().polish(self.btn_connect)
        self.port_combo.setEnabled(True)
        self.baud_combo.setEnabled(True)
        self.btn_send.setEnabled(False)

    def suspend_for_flash(self) -> None:
        if self._ser is not None:
            self._suspended_port = self._ser.port
            self._suspended_baud = self._ser.baudrate
            self.disconnect_port()
        else:
            self._suspended_port = ""

    def resume_after_flash(self) -> None:
        if self._suspended_port:
            port, baud = self._suspended_port, self._suspended_baud
            self._suspended_port = ""
            self.connect_port(port, baud)

    def _on_serial_error(self, msg: str) -> None:
        self._append_text(f"\n[Serial Error] {msg}\n")
        self.disconnect_port()

    def _append_text(self, text: str) -> None:
        if self.cb_timestamp.isChecked() and text and not text.startswith("---"):
            ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            text = f"[{ts}] {text}"
        self.console.moveCursor(QTextCursor.MoveOperation.End)
        self.console.insertPlainText(text)
        if self.cb_autoscroll.isChecked():
            self.console.ensureCursorVisible()

    def send_data(self) -> None:
        if self._ser is None:
            return
        payload = self.send_input.text() + (self.eol_combo.currentData() or "")
        if not payload:
            return
        try:
            self._ser.write(payload.encode("utf-8"))
            self.send_input.clear()
        except Exception as exc:
            self._on_serial_error(str(exc))

    def shutdown(self) -> None:
        self.disconnect_port()


class SdiDebugWidget(QWidget):
    """CH32V003 single-wire SDI debug print viewer using wlink sdi-print or minichlink -T."""

    def __init__(self, tools: ToolPaths, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._tools = tools
        self._proc: Optional[QProcess] = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(6)

        bar = QHBoxLayout()
        bar.setSpacing(6)
        self.backend_combo = QComboBox()
        if tools.wlink_exe:
            self.backend_combo.addItem("wlink sdi-print", "wlink")
        if tools.minichlink_exe:
            self.backend_combo.addItem("minichlink -T", "minichlink")
        self.btn_toggle = QPushButton("Start SDI Monitor")
        self.btn_toggle.setObjectName("primaryBtn")
        self.btn_toggle.setFixedHeight(26)
        self.btn_clear = QPushButton("Clear")
        self.btn_clear.setFixedHeight(26)
        self.lbl_info = QLabel("Reads single-wire printf output from CH32V003 (SWIO).")
        self.lbl_info.setStyleSheet("opacity: 0.75; font-size: 8.5pt;")

        bar.addWidget(self.backend_combo)
        bar.addWidget(self.btn_toggle)
        bar.addWidget(self.btn_clear)
        bar.addWidget(self.lbl_info, 1)
        layout.addLayout(bar)

        self.console = QPlainTextEdit()
        self.console.setObjectName("sdiConsole")
        self.console.setReadOnly(True)
        self.console.setMaximumBlockCount(5000)
        self.console.setStyleSheet('font-family: "Cascadia Code", "Consolas", "Courier New", monospace; font-size: 9.5pt;')
        layout.addWidget(self.console, 1)

        self.btn_toggle.clicked.connect(self.toggle)
        self.btn_clear.clicked.connect(self.console.clear)

    def is_running(self) -> bool:
        return self._proc is not None and self._proc.state() != QProcess.ProcessState.NotRunning

    def toggle(self) -> None:
        if self.is_running():
            self.stop()
        else:
            self.start()

    def start(self) -> None:
        backend = self.backend_combo.currentData()
        if backend == "wlink" and self._tools.wlink_exe:
            prog, args = self._tools.wlink_exe, ["sdi-print"]
        elif backend == "minichlink" and self._tools.minichlink_exe:
            prog, args = self._tools.minichlink_exe, ["-T"]
        else:
            QMessageBox.information(self, "SDI Debug", "Neither wlink nor minichlink is available.")
            return

        proc = QProcess(self)
        self._proc = proc
        proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        proc.readyReadStandardOutput.connect(self._on_output)
        proc.finished.connect(self._on_finished)
        self.console.appendPlainText(f"--- Starting {prog} {' '.join(args)} ---")
        proc.start(prog, args)
        self.btn_toggle.setText("Stop SDI Monitor")
        self.btn_toggle.setObjectName("dangerBtn")
        self.btn_toggle.style().unpolish(self.btn_toggle)
        self.btn_toggle.style().polish(self.btn_toggle)

    def stop(self) -> None:
        if self._proc is not None:
            self._proc.kill()
            self._proc.waitForFinished(1000)
            self._proc = None
        self.btn_toggle.setText("Start SDI Monitor")
        self.btn_toggle.setObjectName("primaryBtn")
        self.btn_toggle.style().unpolish(self.btn_toggle)
        self.btn_toggle.style().polish(self.btn_toggle)

    def _on_output(self) -> None:
        if self._proc is None:
            return
        text = bytes(self._proc.readAllStandardOutput()).decode("utf-8", errors="replace")
        self.console.moveCursor(QTextCursor.MoveOperation.End)
        self.console.insertPlainText(text)
        self.console.ensureCursorVisible()

    def _on_finished(self, code: int, _status) -> None:
        self.console.appendPlainText(f"\n--- SDI monitor exited (code {code}) ---")
        self._proc = None
        self.btn_toggle.setText("Start SDI Monitor")
        self.btn_toggle.setObjectName("primaryBtn")
        self.btn_toggle.style().unpolish(self.btn_toggle)
        self.btn_toggle.style().polish(self.btn_toggle)

    def shutdown(self) -> None:
        self.stop()

"""Code editor with synced line numbers, bracket matching, find/replace, and multi-tab management."""

from __future__ import annotations

import os
from typing import Dict, List, Optional, Tuple

from PySide6.QtCore import QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPen,
    QTextCursor,
    QTextDocument,
    QTextFormat,
    QWheelEvent,
)
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QTabBar,
    QTabWidget,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtGui import QIcon

from .highlighter import (
    MultiLangHighlighter,
    comment_prefix_for_language,
    detect_language,
)
from .matrix_rain import MatrixRainEngine
from .theme import ThemePalette

_OPEN_TO_CLOSE = {"(": ")", "[": "]", "{": "}"}
_CLOSE_TO_OPEN = {")": "(", "]": "[", "}": "{"}


def pick_monospace_font(preferred: str = "", size: int = 11) -> QFont:
    families = set(QFontDatabase.families())
    candidates = [
        preferred,
        "JetBrains Mono",
        "Cascadia Code",
        "Fira Code",
        "Ubuntu Mono",
        "DejaVu Sans Mono",
        "Liberation Mono",
        "Consolas",
        "Courier New",
    ]
    chosen = "Courier New"
    for name in candidates:
        if name and name in families:
            chosen = name
            break
    font = QFont(chosen, size)
    font.setStyleHint(QFont.StyleHint.Monospace)
    font.setFixedPitch(True)
    return font


def _is_binary_file(filepath: str) -> bool:
    try:
        with open(filepath, "rb") as f:
            chunk = f.read(8192)
        return b"\x00" in chunk
    except OSError:
        return False


class LineNumberArea(QWidget):
    def __init__(self, editor: "CodeEditor") -> None:
        super().__init__(editor)
        self._editor = editor

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(self._editor.line_number_area_width(), 0)

    def paintEvent(self, event) -> None:  # noqa: N802
        self._editor.paint_line_numbers(event)


class CodeEditor(QPlainTextEdit):
    cursorPositionInfo = Signal(int, int, int)  # line, col, selected_chars
    zoomRequested = Signal(int)                 # delta (+1 / -1)

    def __init__(
        self,
        palette: ThemePalette,
        language: str = "c",
        font_family: str = "",
        font_size: int = 11,
        tab_width: int = 4,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._palette = palette
        self._language = language
        self._tab_width = tab_width
        self._font_family = font_family
        self._font_size = font_size
        self._search_selections: List[QTextEdit.ExtraSelection] = []
        self._flash_selection: Optional[QTextEdit.ExtraSelection] = None
        self._rain_engine: Optional[MatrixRainEngine] = None

        self.setObjectName("codeEditor")
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.setFont(pick_monospace_font(font_family, font_size))
        self.update_tab_stop()

        self._gutter = LineNumberArea(self)
        self.highlighter = MultiLangHighlighter(self.document(), palette, language)

        self.blockCountChanged.connect(self._update_gutter_width)
        self.updateRequest.connect(self._update_gutter)
        self.cursorPositionChanged.connect(self._on_cursor_changed)
        self.selectionChanged.connect(self._emit_cursor_info)

        self._update_gutter_width(0)
        self._refresh_extra_selections()

    def language(self) -> str:
        return self._language

    def set_language(self, language: str) -> None:
        self._language = language
        self.highlighter.set_language(language)

    def set_rain_engine(self, engine: Optional[MatrixRainEngine]) -> None:
        self._rain_engine = engine
        self._sync_viewport_fill()
        self.viewport().update()

    def _rain_active(self) -> bool:
        return (
            self._palette.name == "matrix"
            and self._rain_engine is not None
            and self._rain_engine.is_enabled()
        )

    def _sync_viewport_fill(self) -> None:
        self.viewport().setAutoFillBackground(not self._rain_active())

    def set_palette(self, palette: ThemePalette) -> None:
        self._palette = palette
        self.highlighter.set_palette(palette)
        self._sync_viewport_fill()
        self._refresh_extra_selections()
        self._gutter.update()
        self.viewport().update()

    def paintEvent(self, event) -> None:  # noqa: N802
        if self._rain_active() and self._rain_engine is not None:
            painter = QPainter(self.viewport())
            painter.fillRect(event.rect(), QColor(self._palette.bg_editor))
            self._rain_engine.paint(painter, self.viewport().rect(), opacity=0.25)
            painter.end()
        super().paintEvent(event)

    def set_editor_font(self, font_family: str, font_size: int) -> None:
        self._font_family = font_family
        self._font_size = max(7, min(32, font_size))
        self.setFont(pick_monospace_font(font_family, self._font_size))
        self.update_tab_stop()
        self._update_gutter_width(0)
        self._gutter.update()

    def update_tab_stop(self) -> None:
        self.setTabStopDistance(self.fontMetrics().horizontalAdvance(" ") * self._tab_width)

    def line_number_area_width(self) -> int:
        digits = max(3, len(str(max(1, self.blockCount()))))
        return 14 + self.fontMetrics().horizontalAdvance("9") * digits

    def _update_gutter_width(self, _count: int) -> None:
        self.setViewportMargins(self.line_number_area_width(), 0, 0, 0)

    def _update_gutter(self, rect: QRect, dy: int) -> None:
        if dy:
            self._gutter.scroll(0, dy)
        else:
            self._gutter.update(0, rect.y(), self._gutter.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self._update_gutter_width(0)

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        cr = self.contentsRect()
        self._gutter.setGeometry(QRect(cr.left(), cr.top(), self.line_number_area_width(), cr.height()))

    def paint_line_numbers(self, event) -> None:
        painter = QPainter(self._gutter)
        painter.fillRect(event.rect(), QColor(self._palette.bg_gutter))
        painter.setFont(self.font())

        # Right border line separating gutter from editor
        painter.setPen(QColor(self._palette.border_subtle))
        right_x = self._gutter.width() - 1
        painter.drawLine(right_x, event.rect().top(), right_x, event.rect().bottom())

        block = self.firstVisibleBlock()
        block_number = block.blockNumber()
        top = round(self.blockBoundingGeometry(block).translated(self.contentOffset()).top())
        bottom = top + round(self.blockBoundingRect(block).height())
        cur_block = self.textCursor().blockNumber()
        normal_color = QColor(self._palette.fg_gutter)
        active_color = QColor(self._palette.fg_gutter_active)
        fm_height = self.fontMetrics().height()

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                painter.setPen(active_color if block_number == cur_block else normal_color)
                painter.drawText(
                    0,
                    top,
                    self._gutter.width() - 8,
                    fm_height,
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                    str(block_number + 1),
                )
            block = block.next()
            top = bottom
            bottom = top + round(self.blockBoundingRect(block).height())
            block_number += 1

    def _on_cursor_changed(self) -> None:
        self._refresh_extra_selections()
        self._gutter.update()
        self._emit_cursor_info()

    def _emit_cursor_info(self) -> None:
        c = self.textCursor()
        line = c.blockNumber() + 1
        col = c.positionInBlock() + 1
        sel = abs(c.selectionEnd() - c.selectionStart())
        self.cursorPositionInfo.emit(line, col, sel)

    def _find_matching_bracket(self) -> List[QTextEdit.ExtraSelection]:
        doc = self.document()
        pos = self.textCursor().position()
        n = doc.characterCount()
        if n <= 1:
            return []

        check_positions = [pos - 1, pos]
        target_pos = -1
        target_ch = ""
        for p in check_positions:
            if 0 <= p < n - 1:
                ch = doc.characterAt(p)
                if ch in _OPEN_TO_CLOSE or ch in _CLOSE_TO_OPEN:
                    target_pos = p
                    target_ch = ch
                    break
        if target_pos == -1:
            return []

        match_pos = -1
        # Bound scan radius so huge files stay instantaneous
        limit = 20000
        if target_ch in _OPEN_TO_CLOSE:
            closing = _OPEN_TO_CLOSE[target_ch]
            depth = 1
            for i in range(target_pos + 1, min(n - 1, target_pos + limit)):
                c = doc.characterAt(i)
                if c == target_ch:
                    depth += 1
                elif c == closing:
                    depth -= 1
                    if depth == 0:
                        match_pos = i
                        break
        else:
            opening = _CLOSE_TO_OPEN[target_ch]
            depth = 1
            for i in range(target_pos - 1, max(-1, target_pos - limit), -1):
                c = doc.characterAt(i)
                if c == target_ch:
                    depth += 1
                elif c == opening:
                    depth -= 1
                    if depth == 0:
                        match_pos = i
                        break

        if match_pos == -1:
            return []

        selections: List[QTextEdit.ExtraSelection] = []
        bg = QColor(self._palette.bracket_match)
        for p in (target_pos, match_pos):
            sel = QTextEdit.ExtraSelection()
            sel.format.setBackground(bg)
            cur = self.textCursor()
            cur.setPosition(p)
            cur.setPosition(p + 1, QTextCursor.MoveMode.KeepAnchor)
            sel.cursor = cur
            selections.append(sel)
        return selections

    def set_search_selections(self, selections: List[QTextEdit.ExtraSelection]) -> None:
        self._search_selections = selections
        self._refresh_extra_selections()

    def _refresh_extra_selections(self) -> None:
        extras: List[QTextEdit.ExtraSelection] = []
        if not self.isReadOnly():
            line_sel = QTextEdit.ExtraSelection()
            if self._palette.name == "matrix":
                line_sel.format.setBackground(QColor(0, 255, 102, 24))
            else:
                line_sel.format.setBackground(QColor(self._palette.bg_current_line))
            line_sel.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
            line_sel.cursor = self.textCursor()
            line_sel.cursor.clearSelection()
            extras.append(line_sel)

        extras.extend(self._search_selections)
        extras.extend(self._find_matching_bracket())
        if self._flash_selection is not None:
            extras.append(self._flash_selection)
        self.setExtraSelections(extras)

    def goto_line(self, line: int, col: int = 1) -> None:
        block = self.document().findBlockByLineNumber(max(0, line - 1))
        if not block.isValid():
            block = self.document().lastBlock()
        cur = QTextCursor(block)
        target_col = max(0, min(col - 1, block.length() - 1))
        if target_col > 0:
            cur.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.MoveAnchor, target_col)
        self.setTextCursor(cur)
        self.centerCursor()
        self.setFocus()

    def toggle_comment(self) -> None:
        prefix = comment_prefix_for_language(self._language)
        raw_prefix = prefix.strip()
        doc = self.document()
        cur = self.textCursor()
        start_pos = cur.selectionStart()
        end_pos = cur.selectionEnd()
        start_block = doc.findBlock(start_pos)
        end_block = doc.findBlock(end_pos)
        if end_pos > start_pos and end_block.position() == end_pos:
            end_block = end_block.previous()

        blocks = []
        b = start_block
        while b.isValid():
            blocks.append(b)
            if b == end_block:
                break
            b = b.next()

        if not blocks:
            return

        # Decide whether to comment or uncomment
        non_empty = [blk.text().lstrip() for blk in blocks if blk.text().strip()]
        uncomment = bool(non_empty) and all(s.startswith(raw_prefix) for s in non_empty)

        cur.beginEditBlock()
        for blk in blocks:
            text = blk.text()
            if not text.strip():
                continue
            bc = QTextCursor(blk)
            lead_len = len(text) - len(text.lstrip())
            bc.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.MoveAnchor, lead_len)
            if uncomment:
                if text[lead_len:].startswith(prefix):
                    bc.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor, len(prefix))
                else:
                    bc.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor, len(raw_prefix))
                bc.removeSelectedText()
            else:
                bc.insertText(prefix)
        cur.endEditBlock()

    def _indent_selection(self, unindent: bool = False) -> None:
        indent = " " * self._tab_width
        cur = self.textCursor()
        if not cur.hasSelection() and not unindent:
            cur.insertText(indent)
            return

        doc = self.document()
        start_block = doc.findBlock(cur.selectionStart())
        end_block = doc.findBlock(cur.selectionEnd())
        if cur.selectionEnd() > cur.selectionStart() and end_block.position() == cur.selectionEnd():
            end_block = end_block.previous()

        cur.beginEditBlock()
        b = start_block
        while b.isValid():
            bc = QTextCursor(b)
            if unindent:
                text = b.text()
                remove_n = 0
                if text.startswith("\t"):
                    remove_n = 1
                else:
                    while remove_n < self._tab_width and remove_n < len(text) and text[remove_n] == " ":
                        remove_n += 1
                if remove_n > 0:
                    bc.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor, remove_n)
                    bc.removeSelectedText()
            else:
                bc.insertText(indent)
            if b == end_block:
                break
            b = b.next()
        cur.endEditBlock()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        key = event.key()
        mods = event.modifiers()

        if key == Qt.Key.Key_Tab and not (mods & Qt.KeyboardModifier.ControlModifier):
            self._indent_selection(unindent=False)
            return
        if key == Qt.Key.Key_Backtab:
            self._indent_selection(unindent=True)
            return
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and not (mods & Qt.KeyboardModifier.ControlModifier):
            cur = self.textCursor()
            line_text = cur.block().text()
            before_cursor = line_text[: cur.positionInBlock()]
            lead = line_text[: len(line_text) - len(line_text.lstrip(" \t"))]
            extra = (" " * self._tab_width) if before_cursor.rstrip().endswith("{") else ""
            cur.insertText("\n" + lead + extra)
            return
        if key == Qt.Key.Key_Slash and (mods & Qt.KeyboardModifier.ControlModifier):
            self.toggle_comment()
            return
        super().keyPressEvent(event)

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            delta = 1 if event.angleDelta().y() > 0 else -1
            self.zoomRequested.emit(delta)
            event.accept()
            return
        super().wheelEvent(event)


class FindReplaceBar(QFrame):
    """Inline VS Code-style Find & Replace bar."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("findBar")
        self._editor: Optional[CodeEditor] = None
        self._palette: Optional[ThemePalette] = None

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 5, 8, 5)
        root.setSpacing(4)

        row1 = QHBoxLayout()
        row1.setSpacing(4)
        self.find_input = QLineEdit()
        self.find_input.setPlaceholderText("Find...")
        self.find_input.setMinimumWidth(220)
        self.match_case_cb = QCheckBox("Aa")
        self.match_case_cb.setToolTip("Match Case")
        self.count_label = QLabel("")
        self.count_label.setMinimumWidth(58)
        self.count_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.btn_prev = QPushButton("Prev")
        self.btn_next = QPushButton("Next")
        self.btn_toggle_replace = QPushButton("Replace")
        self.btn_close = QPushButton("Close")
        for b in (self.btn_prev, self.btn_next, self.btn_toggle_replace, self.btn_close):
            b.setFixedHeight(24)

        row1.addWidget(self.find_input, 1)
        row1.addWidget(self.match_case_cb)
        row1.addWidget(self.count_label)
        row1.addWidget(self.btn_prev)
        row1.addWidget(self.btn_next)
        row1.addWidget(self.btn_toggle_replace)
        row1.addWidget(self.btn_close)
        root.addLayout(row1)

        self.replace_row = QWidget()
        row2 = QHBoxLayout(self.replace_row)
        row2.setContentsMargins(0, 0, 0, 0)
        row2.setSpacing(4)
        self.replace_input = QLineEdit()
        self.replace_input.setPlaceholderText("Replace with...")
        self.btn_replace_one = QPushButton("Replace")
        self.btn_replace_all = QPushButton("Replace All")
        for b in (self.btn_replace_one, self.btn_replace_all):
            b.setFixedHeight(24)
        row2.addWidget(self.replace_input, 1)
        row2.addWidget(self.btn_replace_one)
        row2.addWidget(self.btn_replace_all)
        root.addWidget(self.replace_row)
        self.replace_row.setVisible(False)

        self.find_input.textChanged.connect(self._update_matches)
        self.match_case_cb.toggled.connect(self._update_matches)
        self.find_input.returnPressed.connect(lambda: self.find_next(forward=True))
        self.replace_input.returnPressed.connect(self.replace_current)
        self.btn_next.clicked.connect(lambda: self.find_next(forward=True))
        self.btn_prev.clicked.connect(lambda: self.find_next(forward=False))
        self.btn_toggle_replace.clicked.connect(lambda: self.replace_row.setVisible(not self.replace_row.isVisible()))
        self.btn_replace_one.clicked.connect(self.replace_current)
        self.btn_replace_all.clicked.connect(self.replace_all)
        self.btn_close.clicked.connect(self.hide_bar)

        self.setVisible(False)

    def set_editor(self, editor: Optional[CodeEditor]) -> None:
        if self._editor and self._editor is not editor:
            self._editor.set_search_selections([])
        self._editor = editor
        if self.isVisible():
            self._update_matches()

    def set_palette(self, palette: ThemePalette) -> None:
        self._palette = palette
        if self.isVisible():
            self._update_matches()

    def open_find(self, show_replace: bool = False) -> None:
        if self._editor and self._editor.textCursor().hasSelection():
            sel = self._editor.textCursor().selectedText()
            if "\u2029" not in sel and len(sel) < 120:
                self.find_input.setText(sel)
        self.replace_row.setVisible(show_replace)
        self.setVisible(True)
        self.find_input.setFocus()
        self.find_input.selectAll()
        self._update_matches()

    def hide_bar(self) -> None:
        if self._editor:
            self._editor.set_search_selections([])
            self._editor.setFocus()
        self.setVisible(False)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if event.key() == Qt.Key.Key_Escape:
            self.hide_bar()
            return
        super().keyPressEvent(event)

    def _find_flags(self, forward: bool = True) -> QTextDocument.FindFlag:
        flags = QTextDocument.FindFlag(0)
        if self.match_case_cb.isChecked():
            flags |= QTextDocument.FindFlag.FindCaseSensitively
        if not forward:
            flags |= QTextDocument.FindFlag.FindBackward
        return flags

    def _update_matches(self) -> None:
        if not self._editor:
            self.count_label.setText("")
            return
        needle = self.find_input.text()
        if not needle:
            self.count_label.setText("")
            self._editor.set_search_selections([])
            return

        doc = self._editor.document()
        flags = self._find_flags(forward=True)
        cursor = QTextCursor(doc)
        selections: List[QTextEdit.ExtraSelection] = []
        color = QColor(self._palette.warning_bg if self._palette else "#614d1c")
        max_highlights = 500
        count = 0
        while True:
            found = doc.find(needle, cursor, flags)
            if found.isNull():
                break
            count += 1
            if count <= max_highlights:
                sel = QTextEdit.ExtraSelection()
                sel.format.setBackground(color)
                sel.cursor = found
                selections.append(sel)
            cursor = found
            if count >= 2000:
                break
        self._editor.set_search_selections(selections)
        self.count_label.setText(f"{count}+" if count >= 2000 else f"{count} found")

    def find_next(self, forward: bool = True) -> None:
        if not self._editor:
            return
        needle = self.find_input.text()
        if not needle:
            return
        flags = self._find_flags(forward=forward)
        found = self._editor.find(needle, flags)
        if not found:
            # Wrap around
            cur = self._editor.textCursor()
            cur.movePosition(
                QTextCursor.MoveOperation.Start if forward else QTextCursor.MoveOperation.End
            )
            self._editor.setTextCursor(cur)
            self._editor.find(needle, flags)
        self._editor.centerCursor()

    def replace_current(self) -> None:
        if not self._editor:
            return
        needle = self.find_input.text()
        if not needle:
            return
        cur = self._editor.textCursor()
        selected = cur.selectedText()
        match = (selected == needle) if self.match_case_cb.isChecked() else (selected.lower() == needle.lower())
        if match:
            cur.insertText(self.replace_input.text())
            self._update_matches()
        self.find_next(forward=True)

    def replace_all(self) -> None:
        if not self._editor:
            return
        needle = self.find_input.text()
        if not needle:
            return
        rep = self.replace_input.text()
        doc = self._editor.document()
        flags = self._find_flags(forward=True)
        cur = QTextCursor(doc)
        cur.beginEditBlock()
        pos_cursor = QTextCursor(doc)
        replaced = 0
        while True:
            found = doc.find(needle, pos_cursor, flags)
            if found.isNull():
                break
            found.insertText(rep)
            pos_cursor = found
            replaced += 1
        cur.endEditBlock()
        self._update_matches()
        self.count_label.setText(f"{replaced} repl.")


class _ClosableTabBar(QTabBar):
    middleClicked = Signal(int)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.MiddleButton:
            idx = self.tabAt(event.position().toPoint())
            if idx != -1:
                self.middleClicked.emit(idx)
                return
        super().mouseReleaseEvent(event)


class WelcomeCanvas(QWidget):
    """Centered welcome screen with optional animated Matrix digital rain backdrop."""

    def __init__(self, palette: ThemePalette, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._palette = palette
        self._rain_engine: Optional[MatrixRainEngine] = None
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.hero_card = QFrame(self)
        self.hero_card.setMaximumWidth(560)
        card_layout = QVBoxLayout(self.hero_card)
        card_layout.setContentsMargins(36, 28, 36, 28)
        self.hero_label = QLabel(
            "<div style='text-align:center; line-height:1.75;'>"
            "<span style='font-size:20pt; font-weight:700; letter-spacing:1px;'>RVPC IDE</span><br>"
            "<span style='opacity:0.8;'>Olimex RVPC (CH32V003) Development Environment</span><br><br>"
            "<span>Double-click a file in the Explorer or use <b>File → New RVPC Project</b> to begin.</span><br>"
            "<span style='opacity:0.68; font-size:8.5pt;'>"
            "F7 Build &nbsp;•&nbsp; F5 Flash &nbsp;•&nbsp; Ctrl+S Save &nbsp;•&nbsp; Ctrl+F Find &nbsp;•&nbsp; Ctrl+G Go to Line"
            "</span>"
            "</div>"
        )
        self.hero_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self.hero_label)
        layout.addWidget(self.hero_card)
        self._update_card_style()

    def set_rain_engine(self, engine: Optional[MatrixRainEngine]) -> None:
        self._rain_engine = engine
        self._update_card_style()
        self.update()

    def set_palette(self, palette: ThemePalette) -> None:
        self._palette = palette
        self._update_card_style()
        self.update()

    def _update_card_style(self) -> None:
        p = self._palette
        if p.name == "matrix":
            self.hero_card.setStyleSheet(
                "QFrame { background-color: rgba(4, 12, 7, 210); "
                "border: 1px solid #196b34; border-radius: 10px; }"
                "QLabel { background: transparent; border: none; color: #d2ffe1; }"
            )
        else:
            self.hero_card.setStyleSheet(
                "QFrame { background: transparent; border: none; }"
                f"QLabel {{ background: transparent; border: none; color: {p.fg_primary}; }}"
            )

    def paintEvent(self, event) -> None:  # noqa: N802
        p = self._palette
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(p.bg_editor))
        if p.name == "matrix" and self._rain_engine is not None and self._rain_engine.is_enabled():
            self._rain_engine.paint(painter, self.rect(), opacity=0.78)
        painter.end()


class _TabCloseButton(QToolButton):
    """Crisp × close button rendered inside every editor tab across all themes."""

    def __init__(self, normal_icon: QIcon, hover_icon: QIcon, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("tabCloseBtn")
        self._normal_icon = normal_icon
        self._hover_icon = hover_icon
        self.setIcon(normal_icon)
        self.setIconSize(QSize(11, 11))
        self.setToolTip("Close File (Ctrl+W)")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_icons(self, normal_icon: QIcon, hover_icon: QIcon) -> None:
        self._normal_icon = normal_icon
        self._hover_icon = hover_icon
        self.setIcon(hover_icon if self.underMouse() else normal_icon)

    def enterEvent(self, event) -> None:  # noqa: N802
        self.setIcon(self._hover_icon)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self.setIcon(self._normal_icon)
        super().leaveEvent(event)


class EditorContainer(QWidget):
    """Breadcrumb bar + FindReplaceBar + multi-tab CodeEditor widget."""

    activeFileChanged = Signal(str)
    openFilesChanged = Signal(object)  # set[str] of normalized open paths
    cursorInfoChanged = Signal(int, int, int)
    fileSaved = Signal(str)
    zoomRequested = Signal(int)

    def __init__(
        self,
        palette: ThemePalette,
        icons: Optional[Dict[str, QIcon]] = None,
        font_family: str = "",
        font_size: int = 11,
        tab_width: int = 4,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._palette = palette
        self._icons: Dict[str, QIcon] = icons or {}
        self._font_family = font_family
        self._font_size = font_size
        self._tab_width = tab_width
        self._rain_engine: Optional[MatrixRainEngine] = None

        # Maps normpath -> CodeEditor
        self._editors: Dict[str, CodeEditor] = {}
        self._editor_paths: Dict[CodeEditor, str] = {}
        self._close_buttons: Dict[CodeEditor, _TabCloseButton] = {}
        self._dirty: Dict[str, bool] = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Breadcrumb bar with active-file Close button
        self.breadcrumb_bar = QFrame()
        self.breadcrumb_bar.setObjectName("breadcrumbBar")
        bc_layout = QHBoxLayout(self.breadcrumb_bar)
        bc_layout.setContentsMargins(10, 3, 6, 3)
        bc_layout.setSpacing(6)
        self.breadcrumb_label = QLabel("No file open")
        self.breadcrumb_label.setStyleSheet(f"color: {palette.fg_muted}; font-size: 8.5pt;")
        self.lang_label = QLabel("")
        self.lang_label.setStyleSheet(f"color: {palette.fg_muted}; font-size: 8pt;")

        self.btn_close_active = QToolButton()
        self.btn_close_active.setObjectName("breadcrumbCloseBtn")
        self.btn_close_active.setToolTip("Close Active File (Ctrl+W)")
        self.btn_close_active.setIconSize(QSize(12, 12))
        if "close" in self._icons:
            self.btn_close_active.setIcon(self._icons["close"])
        else:
            self.btn_close_active.setText("×")
        self.btn_close_active.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_close_active.clicked.connect(self.close_current_tab)

        bc_layout.addWidget(self.breadcrumb_label, 1)
        bc_layout.addWidget(self.lang_label)
        bc_layout.addWidget(self.btn_close_active)
        layout.addWidget(self.breadcrumb_bar)

        # Find / Replace bar
        self.find_bar = FindReplaceBar(self)
        self.find_bar.set_palette(palette)
        layout.addWidget(self.find_bar)

        # Tabs (explicit _TabCloseButton per tab guarantees visible × across all Qt styles/themes)
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(False)
        self.tabs.setMovable(True)
        self.tabs.setDocumentMode(True)
        tab_bar = _ClosableTabBar(self.tabs)
        tab_bar.middleClicked.connect(self.close_tab_at)
        self.tabs.setTabBar(tab_bar)
        self.tabs.currentChanged.connect(self._on_tab_changed)
        layout.addWidget(self.tabs, 1)

        # Welcome canvas (supports animated Matrix rain)
        self.welcome_label = WelcomeCanvas(palette, self)
        layout.addWidget(self.welcome_label, 1)
        self._sync_welcome_visibility()

    def set_rain_engine(self, engine: MatrixRainEngine) -> None:
        self._rain_engine = engine
        self.welcome_label.set_rain_engine(engine)
        engine.frameUpdated.connect(self._on_rain_frame)
        for ed in self._editors.values():
            ed.set_rain_engine(engine)

    def _on_rain_frame(self) -> None:
        if self.tabs.count() == 0:
            self.welcome_label.update()
        else:
            ed = self.active_editor()
            if ed is not None:
                ed.viewport().update()

    def _sync_welcome_visibility(self) -> None:
        has_tabs = self.tabs.count() > 0
        self.tabs.setVisible(has_tabs)
        self.welcome_label.setVisible(not has_tabs)
        self.btn_close_active.setVisible(has_tabs)
        if not has_tabs:
            self.breadcrumb_label.setText("No file open")
            self.lang_label.setText("")

    def _emit_open_files(self) -> None:
        self.openFilesChanged.emit({os.path.normcase(p) for p in self._editors.keys()})

    def set_palette(self, palette: ThemePalette, icons: Optional[Dict[str, QIcon]] = None) -> None:
        self._palette = palette
        if icons is not None:
            self._icons = icons
        self.breadcrumb_label.setStyleSheet(f"color: {palette.fg_muted}; font-size: 8.5pt;")
        self.lang_label.setStyleSheet(f"color: {palette.fg_muted}; font-size: 8pt;")
        if "close" in self._icons:
            self.btn_close_active.setIcon(self._icons["close"])
            hover_ic = self._icons.get("close_hover", self._icons["close"])
            for btn in self._close_buttons.values():
                btn.set_icons(self._icons["close"], hover_ic)
        self.find_bar.set_palette(palette)
        self.welcome_label.set_palette(palette)
        for ed in self._editors.values():
            ed.set_palette(palette)

    def set_editor_font(self, font_family: str, font_size: int) -> None:
        self._font_family = font_family
        self._font_size = max(7, min(32, font_size))
        for ed in self._editors.values():
            ed.set_editor_font(font_family, self._font_size)

    def active_editor(self) -> Optional[CodeEditor]:
        w = self.tabs.currentWidget()
        return w if isinstance(w, CodeEditor) else None

    def active_filepath(self) -> str:
        ed = self.active_editor()
        return self._editor_paths.get(ed, "") if ed else ""

    def open_files(self) -> List[str]:
        return list(self._editors.keys())

    def is_dirty(self, filepath: str) -> bool:
        return self._dirty.get(os.path.normpath(filepath), False)

    def has_dirty_tabs(self) -> bool:
        return any(self._dirty.values())

    def open_file(self, filepath: str) -> Optional[CodeEditor]:
        norm = os.path.normpath(os.path.abspath(filepath))
        if norm in self._editors:
            ed = self._editors[norm]
            self.tabs.setCurrentWidget(ed)
            return ed

        if not os.path.isfile(norm):
            return None
        if _is_binary_file(norm):
            QMessageBox.information(self, "Binary File", f"Cannot open binary file:\n{norm}")
            return None

        try:
            with open(norm, "r", encoding="utf-8", errors="replace", newline="") as f:
                content = f.read()
        except Exception as exc:
            QMessageBox.critical(self, "Open Failed", f"Failed to open file:\n{exc}")
            return None

        # Normalize CRLF only inside Qt's document; preserve original line ending flag on save.
        uses_crlf = "\r\n" in content
        lang = detect_language(norm)
        ed = CodeEditor(
            palette=self._palette,
            language=lang,
            font_family=self._font_family,
            font_size=self._font_size,
            tab_width=self._tab_width,
            parent=self.tabs,
        )
        if self._rain_engine is not None:
            ed.set_rain_engine(self._rain_engine)
        ed.setProperty("uses_crlf", uses_crlf)
        ed.setPlainText(content.replace("\r\n", "\n"))
        ed.document().setModified(False)

        ed.document().modificationChanged.connect(lambda mod, p=norm: self._set_dirty(p, mod))
        ed.cursorPositionInfo.connect(self._forward_cursor_info)
        ed.zoomRequested.connect(self.zoomRequested.emit)

        self._editors[norm] = ed
        self._editor_paths[ed] = norm
        self._dirty[norm] = False

        idx = self.tabs.addTab(ed, os.path.basename(norm))
        if "close" in self._icons:
            hover_ic = self._icons.get("close_hover", self._icons["close"])
            close_btn = _TabCloseButton(self._icons["close"], hover_ic, self.tabs.tabBar())
            close_btn.clicked.connect(lambda _=False, target=ed: self.close_tab_for_editor(target))
            self.tabs.tabBar().setTabButton(idx, QTabBar.ButtonPosition.RightSide, close_btn)
            self._close_buttons[ed] = close_btn
        self.tabs.setTabToolTip(idx, norm)
        self.tabs.setCurrentIndex(idx)
        self._sync_welcome_visibility()
        self._emit_open_files()
        return ed

    def _set_dirty(self, norm: str, dirty: bool) -> None:
        self._dirty[norm] = dirty
        ed = self._editors.get(norm)
        if not ed:
            return
        idx = self.tabs.indexOf(ed)
        if idx != -1:
            base = os.path.basename(norm)
            self.tabs.setTabText(idx, f"● {base}" if dirty else base)

    def _forward_cursor_info(self, line: int, col: int, sel: int) -> None:
        ed = self.sender()
        if ed is self.active_editor():
            self.cursorInfoChanged.emit(line, col, sel)

    def _on_tab_changed(self, idx: int) -> None:
        ed = self.tabs.widget(idx)
        if isinstance(ed, CodeEditor):
            path = self._editor_paths.get(ed, "")
            self.breadcrumb_label.setText(path)
            lang = ed.language().upper()
            self.lang_label.setText(lang)
            self.find_bar.set_editor(ed)
            ed._emit_cursor_info()
            self.activeFileChanged.emit(path)
        else:
            self.breadcrumb_label.setText("No file open")
            self.lang_label.setText("")
            self.find_bar.set_editor(None)
            self.activeFileChanged.emit("")

    def save_editor(self, norm: str) -> bool:
        ed = self._editors.get(norm)
        if not ed:
            return False
        text = ed.toPlainText()  # Preserves exact trailing newline!
        uses_crlf = bool(ed.property("uses_crlf"))
        if uses_crlf:
            text = text.replace("\n", "\r\n")
        try:
            with open(norm, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            ed.document().setModified(False)
            self._set_dirty(norm, False)
            self.fileSaved.emit(norm)
            return True
        except Exception as exc:
            QMessageBox.critical(self, "Save Failed", f"Failed to save file:\n{exc}")
            return False

    def save_active(self) -> bool:
        path = self.active_filepath()
        return self.save_editor(path) if path else False

    def save_all(self) -> bool:
        ok = True
        for path, dirty in list(self._dirty.items()):
            if dirty:
                if not self.save_editor(path):
                    ok = False
        return ok

    def save_modified_for_project(self, project_dir: str) -> bool:
        if not project_dir:
            return True
        proj = os.path.normcase(os.path.normpath(project_dir))
        ok = True
        for path, dirty in list(self._dirty.items()):
            if dirty and os.path.normcase(path).startswith(proj):
                if not self.save_editor(path):
                    ok = False
        return ok

    def _confirm_close(self, norm: str) -> bool:
        if not self._dirty.get(norm, False):
            return True
        name = os.path.basename(norm)
        res = QMessageBox.question(
            self,
            "Unsaved Changes",
            f"Do you want to save changes to '{name}'?",
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save,
        )
        if res == QMessageBox.StandardButton.Save:
            return self.save_editor(norm)
        if res == QMessageBox.StandardButton.Discard:
            return True
        return False

    def close_tab_for_editor(self, ed: CodeEditor) -> bool:
        idx = self.tabs.indexOf(ed)
        return self.close_tab_at(idx) if idx != -1 else True

    def close_tab_at(self, idx: int) -> bool:
        ed = self.tabs.widget(idx)
        if not isinstance(ed, CodeEditor):
            return True
        norm = self._editor_paths.get(ed, "")
        if norm and not self._confirm_close(norm):
            return False
        self.tabs.removeTab(idx)
        if norm:
            self._editors.pop(norm, None)
            self._dirty.pop(norm, None)
        self._editor_paths.pop(ed, None)
        self._close_buttons.pop(ed, None)
        ed.deleteLater()
        self._sync_welcome_visibility()
        self._emit_open_files()
        if self.tabs.count() == 0:
            self.activeFileChanged.emit("")
        return True

    def close_current_tab(self) -> bool:
        idx = self.tabs.currentIndex()
        return self.close_tab_at(idx) if idx != -1 else True

    def close_file(self, filepath: str) -> bool:
        target = os.path.normcase(os.path.normpath(os.path.abspath(filepath)))
        for norm, ed in list(self._editors.items()):
            if os.path.normcase(norm) == target:
                return self.close_tab_for_editor(ed)
        return True

    def close_files_under(self, folder_path: str) -> bool:
        prefix = os.path.normcase(os.path.normpath(os.path.abspath(folder_path)))
        matches = [
            ed
            for norm, ed in list(self._editors.items())
            if os.path.normcase(norm) == prefix or os.path.normcase(norm).startswith(prefix + os.sep)
        ]
        for ed in matches:
            if not self.close_tab_for_editor(ed):
                return False
        return True

    def close_all_tabs(self) -> bool:
        for ed in list(self._editor_paths.keys()):
            if not self.close_tab_for_editor(ed):
                return False
        return True

    def confirm_close_all(self) -> bool:
        for norm, dirty in list(self._dirty.items()):
            if dirty and not self._confirm_close(norm):
                return False
        return True

    def rename_open_file(self, old_path: str, new_path: str) -> None:
        old_norm = os.path.normpath(os.path.abspath(old_path))
        new_norm = os.path.normpath(os.path.abspath(new_path))
        ed = self._editors.pop(old_norm, None)
        if not ed:
            return
        dirty = self._dirty.pop(old_norm, False)
        self._editors[new_norm] = ed
        self._editor_paths[ed] = new_norm
        self._dirty[new_norm] = dirty
        ed.set_language(detect_language(new_norm))
        idx = self.tabs.indexOf(ed)
        if idx != -1:
            base = os.path.basename(new_norm)
            self.tabs.setTabText(idx, f"● {base}" if dirty else base)
            self.tabs.setTabToolTip(idx, new_norm)
        if ed is self.active_editor():
            self.breadcrumb_label.setText(new_norm)
            self.lang_label.setText(ed.language().upper())
        self._emit_open_files()

    def close_deleted_path(self, deleted_path: str) -> None:
        target = os.path.normcase(os.path.normpath(os.path.abspath(deleted_path)))
        for norm in list(self._editors.keys()):
            nc = os.path.normcase(norm)
            if nc == target or nc.startswith(target + os.sep):
                ed = self._editors.pop(norm)
                self._dirty.pop(norm, None)
                self._editor_paths.pop(ed, None)
                self._close_buttons.pop(ed, None)
                idx = self.tabs.indexOf(ed)
                if idx != -1:
                    self.tabs.removeTab(idx)
                ed.deleteLater()
        self._sync_welcome_visibility()
        self._emit_open_files()

    def jump_to(self, filepath: str, line: int, col: int = 1) -> None:
        ed = self.open_file(filepath)
        if ed:
            ed.goto_line(line, col)

    def goto_line_dialog(self) -> None:
        ed = self.active_editor()
        if not ed:
            return
        max_line = max(1, ed.blockCount())
        cur_line = ed.textCursor().blockNumber() + 1
        val, ok = QInputDialog.getInt(
            self,
            "Go to Line",
            f"Line number (1 - {max_line}):",
            cur_line,
            1,
            max_line,
        )
        if ok:
            ed.goto_line(val, 1)

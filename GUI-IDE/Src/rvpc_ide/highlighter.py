"""Fast, lag-free multi-language QSyntaxHighlighter with single-pass comment/string scanning."""

from __future__ import annotations

import os
import re
from typing import Dict, List, Tuple

from PySide6.QtGui import QColor, QFont, QSyntaxHighlighter, QTextCharFormat, QTextDocument

from .theme import ThemePalette

_C_EXTENSIONS = {".c", ".h", ".cpp", ".hpp", ".cc", ".cxx", ".hh", ".inl"}
_ASM_EXTENSIONS = {".s", ".asm"}
_INI_EXTENSIONS = {".ini", ".cfg", ".conf"}
_JSON_EXTENSIONS = {".json"}
_MD_EXTENSIONS = {".md", ".markdown"}

_C_KEYWORDS = (
    "auto|break|case|char|const|continue|default|do|double|else|enum|extern|float|"
    "for|goto|if|inline|int|long|register|restrict|return|short|signed|sizeof|static|"
    "struct|switch|typedef|union|unsigned|void|volatile|while|bool|true|false|"
    "__attribute__|__asm__|__asm|__inline|__volatile__|asm|nullptr|class|public|private|"
    "protected|namespace|template|typename|using|new|delete|constexpr|override|virtual"
)

_C_TYPES = (
    "u?int(?:8|16|32|64)_t|size_t|ssize_t|ptrdiff_t|intptr_t|uintptr_t|"
    "FunctionalState|FlagStatus|ITStatus|ErrorStatus|BitAction|"
    "[A-Za-z_][A-Za-z0-9_]*_TypeDef|[A-Za-z_][A-Za-z0-9_]*_InitTypeDef|"
    "GPIO_TypeDef|TIM_TypeDef|USART_TypeDef|SPI_TypeDef|I2C_TypeDef|ADC_TypeDef|"
    "DMA_TypeDef|RCC_TypeDef|EXTI_TypeDef|PWR_TypeDef|AFIO_TypeDef|FLASH_TypeDef"
)

_ASM_REGS = (
    "x(?:[0-9]|[12][0-9]|3[01])|zero|ra|sp|gp|tp|t[0-6]|s(?:[0-9]|1[01])|a[0-7]"
)

_NUMBER_RE = re.compile(r"\b(?:0[xX][0-9a-fA-F]+[uUlL]*|0[bB][01]+[uUlL]*|\d+(?:\.\d+)?(?:[eE][+-]?\d+)?[uUlLfF]*)\b")
_FUNC_RE = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*(?=\()")
_C_KW_RE = re.compile(rf"\b(?:{_C_KEYWORDS})\b")
_C_TYPE_RE = re.compile(rf"\b(?:{_C_TYPES})\b")
_C_MACRO_RE = re.compile(r"^\s*#\s*[A-Za-z_][A-Za-z0-9_]*")

_ASM_DIRECTIVE_RE = re.compile(r"^\s*\.[A-Za-z_][A-Za-z0-9_.]*")
_ASM_LABEL_RE = re.compile(r"^\s*[A-Za-z_.][A-Za-z0-9_.$]*:")
_ASM_REG_RE = re.compile(rf"\b(?:{_ASM_REGS})\b")
_ASM_INSN_RE = re.compile(r"^\s*(?:[A-Za-z_.][A-Za-z0-9_.$]*:\s*)?([a-z][a-z0-9.]*)\b")

_INI_SECTION_RE = re.compile(r"^\s*\[[^\]]+\]")
_INI_KEY_RE = re.compile(r"^\s*([A-Za-z0-9_.\-]+)\s*=")

_JSON_KEY_RE = re.compile(r'"(?:\\.|[^"\\])*"(?=\s*:)')
_JSON_CONST_RE = re.compile(r"\b(?:true|false|null)\b")

_MD_HEADING_RE = re.compile(r"^#{1,6}\s+.*$")
_MD_CODE_RE = re.compile(r"`[^`]+`")
_MD_BOLD_RE = re.compile(r"\*\*[^*]+\*\*")


def detect_language(filepath: str) -> str:
    ext = os.path.splitext(filepath)[1].lower()
    if ext in _C_EXTENSIONS:
        return "c"
    if ext in _ASM_EXTENSIONS:
        return "asm"
    if ext in _INI_EXTENSIONS:
        return "ini"
    if ext in _JSON_EXTENSIONS:
        return "json"
    if ext in _MD_EXTENSIONS:
        return "md"
    return "text"


def _make_fmt(color: str, bold: bool = False, italic: bool = False) -> QTextCharFormat:
    fmt = QTextCharFormat()
    fmt.setForeground(QColor(color))
    if bold:
        fmt.setFontWeight(QFont.Weight.Bold)
    if italic:
        fmt.setFontItalic(True)
    return fmt


def comment_prefix_for_language(language: str) -> str:
    if language == "ini":
        return "; "
    if language == "asm":
        return "# "
    return "// "


class MultiLangHighlighter(QSyntaxHighlighter):
    """Per-block highlighter using a fast single-pass lexer for strings and comments."""

    STATE_NORMAL = 0
    STATE_MULTILINE_COMMENT = 1

    def __init__(self, document: QTextDocument, palette: ThemePalette, language: str = "c") -> None:
        super().__init__(document)
        self.language = language
        self._palette = palette
        self._fmts: Dict[str, QTextCharFormat] = {}
        self._rebuild_formats()

    def _rebuild_formats(self) -> None:
        p = self._palette
        self._fmts = {
            "keyword": _make_fmt(p.syn_keyword, bold=False),
            "type": _make_fmt(p.syn_type),
            "macro": _make_fmt(p.syn_macro),
            "string": _make_fmt(p.syn_string),
            "number": _make_fmt(p.syn_number),
            "comment": _make_fmt(p.syn_comment, italic=True),
            "function": _make_fmt(p.syn_function),
            "register": _make_fmt(p.syn_register),
            "section": _make_fmt(p.syn_section, bold=True),
            "key": _make_fmt(p.syn_key),
            "heading": _make_fmt(p.syn_keyword, bold=True),
            "code": _make_fmt(p.syn_string),
            "bold": _make_fmt(p.fg_primary, bold=True),
        }

    def set_palette(self, palette: ThemePalette) -> None:
        self._palette = palette
        self._rebuild_formats()
        self.rehighlight()

    def set_language(self, language: str) -> None:
        if language != self.language:
            self.language = language
            self.rehighlight()

    def highlightBlock(self, text: str) -> None:  # noqa: N802
        lang = self.language
        if lang == "text" or not text:
            return
        if lang == "c":
            self._highlight_c(text)
        elif lang == "asm":
            self._highlight_asm(text)
        elif lang == "ini":
            self._highlight_ini(text)
        elif lang == "json":
            self._highlight_json(text)
        elif lang == "md":
            self._highlight_md(text)

    def _scan_strings_and_comments(
        self,
        text: str,
        line_comment_tokens: Tuple[str, ...] = ("//",),
        allow_block_comments: bool = True,
    ) -> List[Tuple[int, int, str]]:
        """Single-pass scan returning masked spans (start, end, 'string'|'comment')."""
        spans: List[Tuple[int, int, str]] = []
        n = len(text)
        i = 0
        in_block = allow_block_comments and (self.previousBlockState() == self.STATE_MULTILINE_COMMENT)
        block_start = 0 if in_block else -1

        while i < n:
            if in_block:
                end = text.find("*/", i)
                if end == -1:
                    spans.append((block_start, n, "comment"))
                    self.setCurrentBlockState(self.STATE_MULTILINE_COMMENT)
                    return spans
                spans.append((block_start, end + 2, "comment"))
                i = end + 2
                in_block = False
                block_start = -1
                continue

            ch = text[i]
            # String or char literal
            if ch == '"' or ch == "'":
                quote = ch
                start = i
                i += 1
                while i < n:
                    c2 = text[i]
                    if c2 == "\\" and i + 1 < n:
                        i += 2
                        continue
                    if c2 == quote:
                        i += 1
                        break
                    i += 1
                spans.append((start, i, "string"))
                continue

            # Block comment start
            if allow_block_comments and ch == "/" and i + 1 < n and text[i + 1] == "*":
                in_block = True
                block_start = i
                i += 2
                continue

            # Line comment start
            matched_lc = False
            for tok in line_comment_tokens:
                if text.startswith(tok, i):
                    spans.append((i, n, "comment"))
                    self.setCurrentBlockState(self.STATE_NORMAL)
                    return spans
            if not matched_lc:
                i += 1

        self.setCurrentBlockState(
            self.STATE_MULTILINE_COMMENT if in_block else self.STATE_NORMAL
        )
        return spans

    def _apply_masked_regex(
        self,
        text: str,
        spans: List[Tuple[int, int, str]],
        regex: re.Pattern[str],
        fmt: QTextCharFormat,
        group: int = 0,
    ) -> None:
        if not spans:
            for m in regex.finditer(text):
                self.setFormat(m.start(group), m.end(group) - m.start(group), fmt)
            return

        # Build unmasked segments once.
        for m in regex.finditer(text):
            s = m.start(group)
            e = m.end(group)
            blocked = False
            for sp_s, sp_e, _ in spans:
                if s >= sp_s and s < sp_e:
                    blocked = True
                    break
                if sp_s > s:
                    break
            if not blocked:
                self.setFormat(s, e - s, fmt)

    def _highlight_c(self, text: str) -> None:
        # Fast path for huge numeric array lines (e.g. chardefs.h)
        spans = self._scan_strings_and_comments(text, ("//",), allow_block_comments=True)

        # Preprocessor directive on non-comment line
        if text.lstrip().startswith("#"):
            m = _C_MACRO_RE.match(text)
            if m and not (spans and spans[0][0] == 0 and spans[0][2] == "comment"):
                self.setFormat(m.start(), m.end() - m.start(), self._fmts["macro"])
                # Highlight <header.h> on #include lines
                if "include" in m.group(0):
                    inc = re.search(r"<[^>]+>", text)
                    if inc:
                        self.setFormat(inc.start(), inc.end() - inc.start(), self._fmts["string"])

        self._apply_masked_regex(text, spans, _NUMBER_RE, self._fmts["number"])
        self._apply_masked_regex(text, spans, _FUNC_RE, self._fmts["function"], group=1)
        self._apply_masked_regex(text, spans, _C_TYPE_RE, self._fmts["type"])
        self._apply_masked_regex(text, spans, _C_KW_RE, self._fmts["keyword"])

        # Paint strings and comments last so they always win cleanly.
        for s, e, kind in spans:
            self.setFormat(s, e - s, self._fmts[kind])

    def _highlight_asm(self, text: str) -> None:
        spans = self._scan_strings_and_comments(text, ("//", ";", "#"), allow_block_comments=True)
        self._apply_masked_regex(text, spans, _ASM_DIRECTIVE_RE, self._fmts["macro"])
        self._apply_masked_regex(text, spans, _ASM_LABEL_RE, self._fmts["function"])
        self._apply_masked_regex(text, spans, _ASM_INSN_RE, self._fmts["keyword"], group=1)
        self._apply_masked_regex(text, spans, _ASM_REG_RE, self._fmts["register"])
        self._apply_masked_regex(text, spans, _NUMBER_RE, self._fmts["number"])
        for s, e, kind in spans:
            self.setFormat(s, e - s, self._fmts[kind])

    def _highlight_ini(self, text: str) -> None:
        self.setCurrentBlockState(self.STATE_NORMAL)
        stripped = text.lstrip()
        if stripped.startswith(";") or stripped.startswith("#"):
            self.setFormat(0, len(text), self._fmts["comment"])
            return
        # Handle inline comments
        comment_pos = len(text)
        for tok in (";", " #"):
            idx = text.find(tok)
            if idx != -1 and idx < comment_pos:
                comment_pos = idx
        code_part = text[:comment_pos]
        ms = _INI_SECTION_RE.match(code_part)
        if ms:
            self.setFormat(ms.start(), ms.end() - ms.start(), self._fmts["section"])
        else:
            mk = _INI_KEY_RE.match(code_part)
            if mk:
                self.setFormat(mk.start(1), mk.end(1) - mk.start(1), self._fmts["key"])
        if comment_pos < len(text):
            self.setFormat(comment_pos, len(text) - comment_pos, self._fmts["comment"])

    def _highlight_json(self, text: str) -> None:
        spans = self._scan_strings_and_comments(text, (), allow_block_comments=False)
        self._apply_masked_regex(text, spans, _NUMBER_RE, self._fmts["number"])
        self._apply_masked_regex(text, spans, _JSON_CONST_RE, self._fmts["keyword"])
        for s, e, kind in spans:
            self.setFormat(s, e - s, self._fmts[kind])
        # Color JSON keys differently from string values
        for m in _JSON_KEY_RE.finditer(text):
            self.setFormat(m.start(), m.end() - m.start(), self._fmts["key"])

    def _highlight_md(self, text: str) -> None:
        self.setCurrentBlockState(self.STATE_NORMAL)
        if _MD_HEADING_RE.match(text):
            self.setFormat(0, len(text), self._fmts["heading"])
            return
        for m in _MD_BOLD_RE.finditer(text):
            self.setFormat(m.start(), m.end() - m.start(), self._fmts["bold"])
        for m in _MD_CODE_RE.finditer(text):
            self.setFormat(m.start(), m.end() - m.start(), self._fmts["code"])

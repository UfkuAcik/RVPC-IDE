"""Curated multi-theme suite (9 themes incl. animated Matrix Rain), QSS builder, and vector icons."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

_ASSETS_DIR = Path(__file__).resolve().parent / "assets"


def asset_url(filename: str) -> str:
    """Return a QSS-safe forward-slash path for bundled SVG assets."""
    return (_ASSETS_DIR / filename).as_posix()


@dataclass(frozen=True)
class ThemePalette:
    name: str
    display_name: str
    is_dark: bool
    swatch: str
    # Base surfaces
    bg_window: str
    bg_editor: str
    bg_sidebar: str
    bg_panel: str
    bg_header: str
    bg_input: str
    bg_hover: str
    bg_selection: str
    bg_current_line: str
    bg_gutter: str
    bg_statusbar: str
    bg_card: str
    # Borders
    border: str
    border_subtle: str
    # Text
    fg_primary: str
    fg_secondary: str
    fg_muted: str
    fg_gutter: str
    fg_gutter_active: str
    fg_statusbar: str
    # Accents & semantic
    accent: str
    accent_hover: str
    success: str
    success_bg: str
    warning: str
    warning_bg: str
    error: str
    error_bg: str
    info: str
    bracket_match: str
    # Syntax
    syn_keyword: str
    syn_type: str
    syn_macro: str
    syn_string: str
    syn_number: str
    syn_comment: str
    syn_function: str
    syn_register: str
    syn_section: str
    syn_key: str
    syn_operator: str
    chevron_asset: str = "chevron-down-dark.svg"


DARK_PALETTE = ThemePalette(
    name="dark",
    display_name="Dark+",
    is_dark=True,
    swatch="#0e639c",
    bg_window="#181818",
    bg_editor="#1e1e1e",
    bg_sidebar="#252526",
    bg_panel="#1b1b1c",
    bg_header="#2d2d30",
    bg_input="#3c3c3c",
    bg_hover="#2a2d2e",
    bg_selection="#264f78",
    bg_current_line="#28282b",
    bg_gutter="#1e1e1e",
    bg_statusbar="#007acc",
    bg_card="#2b2b2e",
    border="#3c3c3c",
    border_subtle="#2e2e32",
    fg_primary="#d4d4d4",
    fg_secondary="#cccccc",
    fg_muted="#8b949e",
    fg_gutter="#6e7681",
    fg_gutter_active="#c6c6c6",
    fg_statusbar="#ffffff",
    accent="#0e639c",
    accent_hover="#1177bb",
    success="#3fb950",
    success_bg="#183422",
    warning="#e3b341",
    warning_bg="#3a2f15",
    error="#f85149",
    error_bg="#3d1e1e",
    info="#58a6ff",
    bracket_match="#3b5a7a",
    syn_keyword="#569cd6",
    syn_type="#4ec9b0",
    syn_macro="#c586c0",
    syn_string="#ce9178",
    syn_number="#b5cea8",
    syn_comment="#6a9955",
    syn_function="#dcdcaa",
    syn_register="#9cdcfe",
    syn_section="#569cd6",
    syn_key="#9cdcfe",
    syn_operator="#d4d4d4",
)

LIGHT_PALETTE = ThemePalette(
    name="light",
    display_name="Light",
    is_dark=False,
    swatch="#0969da",
    bg_window="#f3f3f3",
    bg_editor="#ffffff",
    bg_sidebar="#f3f3f3",
    bg_panel="#fafafa",
    bg_header="#eaecef",
    bg_input="#ffffff",
    bg_hover="#e4e6e8",
    bg_selection="#add6ff",
    bg_current_line="#f4f7fb",
    bg_gutter="#f8f9fa",
    bg_statusbar="#0066b8",
    bg_card="#ffffff",
    border="#d0d7de",
    border_subtle="#e5e8ec",
    fg_primary="#1f2328",
    fg_secondary="#32383f",
    fg_muted="#656d76",
    fg_gutter="#8c959f",
    fg_gutter_active="#1f2328",
    fg_statusbar="#ffffff",
    accent="#0066b8",
    accent_hover="#005a9e",
    success="#1a7f37",
    success_bg="#dafbe1",
    warning="#9a6700",
    warning_bg="#fff8c5",
    error="#cf222e",
    error_bg="#ffebe9",
    info="#0969da",
    bracket_match="#c8e1ff",
    syn_keyword="#0550ae",
    syn_type="#0f766e",
    syn_macro="#8250df",
    syn_string="#a31515",
    syn_number="#098658",
    syn_comment="#008000",
    syn_function="#795e26",
    syn_register="#001080",
    syn_section="#0550ae",
    syn_key="#0451a5",
    syn_operator="#1f2328",
    chevron_asset="chevron-down-light.svg",
)

MATRIX_PALETTE = ThemePalette(
    name="matrix",
    display_name="Matrix Rain (Animated)",
    is_dark=True,
    swatch="#00ff66",
    bg_window="#040905",
    bg_editor="#050b07",
    bg_sidebar="#07110a",
    bg_panel="#040b06",
    bg_header="#09160d",
    bg_input="#0b1f11",
    bg_hover="#0f2917",
    bg_selection="#114b24",
    bg_current_line="#0b2413",
    bg_gutter="#040905",
    bg_statusbar="#0b3d1e",
    bg_card="#0a190f",
    border="#164d28",
    border_subtle="#0e311a",
    fg_primary="#d2ffe1",
    fg_secondary="#9ef7bc",
    fg_muted="#4f9968",
    fg_gutter="#2f6e44",
    fg_gutter_active="#00ff66",
    fg_statusbar="#c9ffd9",
    accent="#0d8a3e",
    accent_hover="#12b050",
    success="#00ff66",
    success_bg="#092b15",
    warning="#c4f542",
    warning_bg="#212b0a",
    error="#ff4d6d",
    error_bg="#330f18",
    info="#38ef7d",
    bracket_match="#185c30",
    syn_keyword="#00ff66",
    syn_type="#4dffb8",
    syn_macro="#a8ff60",
    syn_string="#80ffdb",
    syn_number="#e6ff66",
    syn_comment="#3b7a52",
    syn_function="#c8ff96",
    syn_register="#5efce8",
    syn_section="#00ff66",
    syn_key="#6ef2a6",
    syn_operator="#9ef7bc",
    chevron_asset="chevron-down-matrix.svg",
)

CYBERPUNK_PALETTE = ThemePalette(
    name="cyberpunk",
    display_name="Cyberpunk Neon",
    is_dark=True,
    swatch="#ff2a85",
    bg_window="#0b0816",
    bg_editor="#0e0b1a",
    bg_sidebar="#130f24",
    bg_panel="#0c0918",
    bg_header="#1a1430",
    bg_input="#21193d",
    bg_hover="#281f47",
    bg_selection="#431c5d",
    bg_current_line="#1a1433",
    bg_gutter="#0e0b1a",
    bg_statusbar="#7d1650",
    bg_card="#18132d",
    border="#3b2667",
    border_subtle="#261942",
    fg_primary="#f0e8ff",
    fg_secondary="#cfc2e8",
    fg_muted="#8b78b3",
    fg_gutter="#5b4980",
    fg_gutter_active="#00f0ff",
    fg_statusbar="#ffffff",
    accent="#c71f72",
    accent_hover="#e82e89",
    success="#00f5a0",
    success_bg="#0c332b",
    warning="#ffd60a",
    warning_bg="#362d08",
    error="#ff3366",
    error_bg="#3d1022",
    info="#00f0ff",
    bracket_match="#4a206b",
    syn_keyword="#ff2a85",
    syn_type="#00f0ff",
    syn_macro="#bd93f9",
    syn_string="#ffe66d",
    syn_number="#ff9e00",
    syn_comment="#6e5a96",
    syn_function="#5dfdbf",
    syn_register="#80ffea",
    syn_section="#ff2a85",
    syn_key="#00f0ff",
    syn_operator="#f0e8ff",
)

AMBER_PALETTE = ThemePalette(
    name="amber",
    display_name="Amber Retro CRT",
    is_dark=True,
    swatch="#ffb000",
    bg_window="#0d0a05",
    bg_editor="#130f09",
    bg_sidebar="#18130b",
    bg_panel="#100c06",
    bg_header="#20190e",
    bg_input="#2b2112",
    bg_hover="#332716",
    bg_selection="#5c3d0c",
    bg_current_line="#21190c",
    bg_gutter="#130f09",
    bg_statusbar="#7a4e00",
    bg_card="#1f180e",
    border="#4d3716",
    border_subtle="#30230f",
    fg_primary="#ffe2a8",
    fg_secondary="#f0c878",
    fg_muted="#9e7f48",
    fg_gutter="#6b542d",
    fg_gutter_active="#ffb000",
    fg_statusbar="#fff5dc",
    accent="#b57400",
    accent_hover="#d98c00",
    success="#c5e063",
    success_bg="#293011",
    warning="#ffb000",
    warning_bg="#382506",
    error="#ff6b35",
    error_bg="#3b190d",
    info="#ffd166",
    bracket_match="#593f14",
    syn_keyword="#ffb000",
    syn_type="#ffcf70",
    syn_macro="#ff884d",
    syn_string="#f5d78e",
    syn_number="#d9ed92",
    syn_comment="#80653a",
    syn_function="#ffe6a3",
    syn_register="#ff9f1c",
    syn_section="#ffb000",
    syn_key="#ffcf70",
    syn_operator="#ffe2a8",
    chevron_asset="chevron-down-amber.svg",
)

DRACULA_PALETTE = ThemePalette(
    name="dracula",
    display_name="Dracula",
    is_dark=True,
    swatch="#bd93f9",
    bg_window="#21222c",
    bg_editor="#282a36",
    bg_sidebar="#21222c",
    bg_panel="#1e1f29",
    bg_header="#303241",
    bg_input="#383b4c",
    bg_hover="#3a3d4e",
    bg_selection="#44475a",
    bg_current_line="#323544",
    bg_gutter="#282a36",
    bg_statusbar="#6272a4",
    bg_card="#2f3241",
    border="#44475a",
    border_subtle="#343746",
    fg_primary="#f8f8f2",
    fg_secondary="#e2e2dc",
    fg_muted="#8b95b5",
    fg_gutter="#6272a4",
    fg_gutter_active="#f8f8f2",
    fg_statusbar="#f8f8f2",
    accent="#7b52b8",
    accent_hover="#9668db",
    success="#50fa7b",
    success_bg="#1d3b27",
    warning="#f1fa8c",
    warning_bg="#3d3b1e",
    error="#ff5555",
    error_bg="#421c20",
    info="#8be9fd",
    bracket_match="#4b4f68",
    syn_keyword="#ff79c6",
    syn_type="#8be9fd",
    syn_macro="#bd93f9",
    syn_string="#f1fa8c",
    syn_number="#bd93f9",
    syn_comment="#6272a4",
    syn_function="#50fa7b",
    syn_register="#ffb86c",
    syn_section="#ff79c6",
    syn_key="#8be9fd",
    syn_operator="#ff79c6",
)

NORD_PALETTE = ThemePalette(
    name="nord",
    display_name="Nord Frost",
    is_dark=True,
    swatch="#88c0d0",
    bg_window="#242933",
    bg_editor="#2e3440",
    bg_sidebar="#272c36",
    bg_panel="#242933",
    bg_header="#323846",
    bg_input="#3b4252",
    bg_hover="#434c5e",
    bg_selection="#434c5e",
    bg_current_line="#353c4a",
    bg_gutter="#2e3440",
    bg_statusbar="#4c566a",
    bg_card="#333a47",
    border="#434c5e",
    border_subtle="#373e4d",
    fg_primary="#e5e9f0",
    fg_secondary="#d8dee9",
    fg_muted="#8892a4",
    fg_gutter="#616e88",
    fg_gutter_active="#d8dee9",
    fg_statusbar="#eceff4",
    accent="#5e81ac",
    accent_hover="#6e93bf",
    success="#a3be8c",
    success_bg="#2b3629",
    warning="#ebcb8b",
    warning_bg="#3d3525",
    error="#bf616a",
    error_bg="#3f262a",
    info="#88c0d0",
    bracket_match="#4c566a",
    syn_keyword="#81a1c1",
    syn_type="#8fbcbb",
    syn_macro="#b48ead",
    syn_string="#a3be8c",
    syn_number="#b48ead",
    syn_comment="#6b7891",
    syn_function="#88c0d0",
    syn_register="#d08770",
    syn_section="#81a1c1",
    syn_key="#88c0d0",
    syn_operator="#81a1c1",
)

MONOKAI_PALETTE = ThemePalette(
    name="monokai",
    display_name="Monokai Pro",
    is_dark=True,
    swatch="#ffd866",
    bg_window="#1f201b",
    bg_editor="#272822",
    bg_sidebar="#22231e",
    bg_panel="#1d1e19",
    bg_header="#2e2f29",
    bg_input="#3a3b34",
    bg_hover="#3f4038",
    bg_selection="#49483e",
    bg_current_line="#31322b",
    bg_gutter="#272822",
    bg_statusbar="#5b594b",
    bg_card="#2f302a",
    border="#49483e",
    border_subtle="#363730",
    fg_primary="#f8f8f2",
    fg_secondary="#e0dfd8",
    fg_muted="#908f82",
    fg_gutter="#6b6a5f",
    fg_gutter_active="#f8f8f2",
    fg_statusbar="#f8f8f2",
    accent="#8f7222",
    accent_hover="#b08e2e",
    success="#a9dc76",
    success_bg="#2b3820",
    warning="#ffd866",
    warning_bg="#3d3419",
    error="#ff6188",
    error_bg="#401d27",
    info="#78dce8",
    bracket_match="#525145",
    syn_keyword="#ff6188",
    syn_type="#78dce8",
    syn_macro="#ab9df2",
    syn_string="#ffd866",
    syn_number="#ab9df2",
    syn_comment="#757468",
    syn_function="#a9dc76",
    syn_register="#fc9867",
    syn_section="#ff6188",
    syn_key="#78dce8",
    syn_operator="#ff6188",
)

OCEAN_PALETTE = ThemePalette(
    name="ocean",
    display_name="Oceanic Teal",
    is_dark=True,
    swatch="#2dd4bf",
    bg_window="#0b131b",
    bg_editor="#0f1923",
    bg_sidebar="#111d28",
    bg_panel="#0c151e",
    bg_header="#162433",
    bg_input="#1c2e40",
    bg_hover="#20354a",
    bg_selection="#1b4d66",
    bg_current_line="#152534",
    bg_gutter="#0f1923",
    bg_statusbar="#0e6473",
    bg_card="#152432",
    border="#243c52",
    border_subtle="#1a2c3d",
    fg_primary="#e2eef7",
    fg_secondary="#bfd4e6",
    fg_muted="#6f8fa8",
    fg_gutter="#4b6880",
    fg_gutter_active="#2dd4bf",
    fg_statusbar="#f0fdff",
    accent="#0d7a8a",
    accent_hover="#1296a8",
    success="#2dd4bf",
    success_bg="#0c302e",
    warning="#fbbf24",
    warning_bg="#36280d",
    error="#fb7185",
    error_bg="#3d1722",
    info="#38bdf8",
    bracket_match="#21506b",
    syn_keyword="#38bdf8",
    syn_type="#2dd4bf",
    syn_macro="#a78bfa",
    syn_string="#fde68a",
    syn_number="#fb923c",
    syn_comment="#52718a",
    syn_function="#5eead4",
    syn_register="#7dd3fc",
    syn_section="#38bdf8",
    syn_key="#2dd4bf",
    syn_operator="#7dd3fc",
)

THEME_LIST: List[ThemePalette] = [
    DARK_PALETTE,
    LIGHT_PALETTE,
    MATRIX_PALETTE,
    CYBERPUNK_PALETTE,
    AMBER_PALETTE,
    DRACULA_PALETTE,
    NORD_PALETTE,
    MONOKAI_PALETTE,
    OCEAN_PALETTE,
]

THEMES: Dict[str, ThemePalette] = {t.name: t for t in THEME_LIST}


def get_palette(theme_name: str) -> ThemePalette:
    return THEMES.get(theme_name, DARK_PALETTE)


def _blend_hex(hex_a: str, hex_b: str, t: float) -> str:
    ca = QColor(hex_a)
    cb = QColor(hex_b)
    r = int(ca.red() + (cb.red() - ca.red()) * t)
    g = int(ca.green() + (cb.green() - ca.green()) * t)
    b = int(ca.blue() + (cb.blue() - ca.blue()) * t)
    return QColor(r, g, b).name()


def build_stylesheet(p: ThemePalette) -> str:
    chevron = asset_url(p.chevron_asset)
    if p.name == "dark":
        tb_bg = "#232327"
        tb_ctrl_bg = "#2d2d33"
        tb_ctrl_hover = "#383840"
        tb_ctrl_pressed = "#26262b"
        tb_ctrl_border = "#3e3e47"
        tb_ctrl_hover_border = "#555562"
        tb_input_bg = "#1b1b1f"
        tb_build_bg = "#1c4f82"
        tb_build_hover = "#24619e"
        tb_build_border = "#2d6fb2"
        tb_flash_bg = "#1b6539"
        tb_flash_hover = "#237d48"
        tb_flash_border = "#2c8c53"
        tb_stop_bg = "#7a2328"
        tb_stop_hover = "#942b31"
        tb_stop_border = "#f85149"
        tb_sep = "#3a3a42"
        tb_disabled_bg = "#26262b"
        tb_disabled_fg = "#666670"
        tb_disabled_border = "#32323a"
    elif p.name == "light":
        tb_bg = "#f6f8fa"
        tb_ctrl_bg = "#ffffff"
        tb_ctrl_hover = "#eef1f4"
        tb_ctrl_pressed = "#e4e8ec"
        tb_ctrl_border = "#d0d7de"
        tb_ctrl_hover_border = "#aeb8c2"
        tb_input_bg = "#ffffff"
        tb_build_bg = "#0969da"
        tb_build_hover = "#0550ae"
        tb_build_border = "#0550ae"
        tb_flash_bg = "#1a7f37"
        tb_flash_hover = "#116329"
        tb_flash_border = "#116329"
        tb_stop_bg = "#cf222e"
        tb_stop_hover = "#a40e26"
        tb_stop_border = "#a40e26"
        tb_sep = "#d0d7de"
        tb_disabled_bg = "#f0f2f4"
        tb_disabled_fg = "#9aa3ad"
        tb_disabled_border = "#e1e5ea"
    else:
        tb_bg = p.bg_header
        tb_ctrl_bg = p.bg_card
        tb_ctrl_hover = p.bg_hover
        tb_ctrl_pressed = p.bg_window
        tb_ctrl_border = p.border
        tb_ctrl_hover_border = _blend_hex(p.border, p.accent, 0.65)
        tb_input_bg = p.bg_editor
        tb_build_bg = p.accent
        tb_build_hover = p.accent_hover
        tb_build_border = _blend_hex(p.accent, "#ffffff", 0.18)
        tb_flash_bg = _blend_hex(p.bg_editor, p.success, 0.42)
        tb_flash_hover = _blend_hex(p.bg_editor, p.success, 0.56)
        tb_flash_border = p.success
        tb_stop_bg = _blend_hex(p.bg_editor, p.error, 0.52)
        tb_stop_hover = _blend_hex(p.bg_editor, p.error, 0.68)
        tb_stop_border = p.error
        tb_sep = p.border
        tb_disabled_bg = p.bg_panel
        tb_disabled_fg = p.fg_muted
        tb_disabled_border = p.border_subtle

    editor_bg_qss = "transparent" if p.name == "matrix" else p.bg_editor
    ui_fonts = '"Segoe UI", "Inter", "Cantarell", "Ubuntu", "Noto Sans", "DejaVu Sans", sans-serif'

    return f"""
QMainWindow, QDialog {{
    background-color: {p.bg_window};
    color: {p.fg_primary};
    font-family: {ui_fonts};
    font-size: 9pt;
}}
QWidget {{
    color: {p.fg_primary};
    font-family: {ui_fonts};
    font-size: 9pt;
}}
QMenuBar {{
    background-color: {p.bg_header};
    color: {p.fg_secondary};
    border-bottom: 1px solid {p.border_subtle};
    padding: 1px 4px;
}}
QMenuBar::item {{
    background: transparent;
    padding: 4px 8px;
    border-radius: 4px;
}}
QMenuBar::item:selected {{
    background-color: {p.bg_hover};
    color: {p.fg_primary};
}}
QMenu {{
    background-color: {p.bg_sidebar};
    color: {p.fg_primary};
    border: 1px solid {p.border};
    padding: 4px;
}}
QMenu::item {{
    padding: 5px 24px 5px 10px;
    border-radius: 4px;
}}
QMenu::item:selected {{
    background-color: {p.accent};
    color: #ffffff;
}}
QMenu::separator {{
    height: 1px;
    background-color: {p.border};
    margin: 4px 8px;
}}
QToolBar#mainToolbar {{
    background-color: {tb_bg};
    border-bottom: 1px solid {p.border};
    spacing: 6px;
    padding: 6px 10px;
}}
QLabel#toolbarLabel {{
    color: {p.fg_muted};
    font-size: 8.5pt;
    font-weight: 500;
    padding-left: 2px;
    padding-right: 0px;
    background: transparent;
}}
QFrame#toolbarSep {{
    background-color: {tb_sep};
    border: none;
    max-width: 1px;
    min-width: 1px;
    margin: 5px 4px;
}}
QToolButton {{
    background-color: {tb_ctrl_bg};
    color: {p.fg_primary};
    border: 1px solid {tb_ctrl_border};
    border-radius: 6px;
    padding: 0px 10px;
    height: 26px;
    font-size: 8.75pt;
    font-weight: 500;
}}
QToolButton:hover {{
    background-color: {tb_ctrl_hover};
    border-color: {tb_ctrl_hover_border};
    color: {p.fg_primary};
}}
QToolButton:pressed {{
    background-color: {tb_ctrl_pressed};
}}
QToolButton:disabled {{
    background-color: {tb_disabled_bg};
    color: {tb_disabled_fg};
    border-color: {tb_disabled_border};
}}
QToolButton#themeBtn {{
    padding: 0px;
}}
QToolButton#themeBtn::menu-indicator {{
    image: none;
    width: 0px;
}}
QToolButton#buildBtn {{
    background-color: {tb_build_bg};
    color: #ffffff;
    border: 1px solid {tb_build_border};
    font-weight: 600;
}}
QToolButton#buildBtn:hover {{
    background-color: {tb_build_hover};
    border-color: {tb_build_border};
    color: #ffffff;
}}
QToolButton#buildBtn:disabled {{
    background-color: {tb_disabled_bg};
    color: {tb_disabled_fg};
    border-color: {tb_disabled_border};
}}
QToolButton#flashBtn {{
    background-color: {tb_flash_bg};
    color: #ffffff;
    border: 1px solid {tb_flash_border};
    font-weight: 600;
}}
QToolButton#flashBtn:hover {{
    background-color: {tb_flash_hover};
    border-color: {tb_flash_border};
    color: #ffffff;
}}
QToolButton#flashBtn:disabled {{
    background-color: {tb_disabled_bg};
    color: {tb_disabled_fg};
    border-color: {tb_disabled_border};
}}
QToolButton#stopBtn {{
    background-color: {tb_stop_bg};
    color: #ffffff;
    border: 1px solid {tb_stop_border};
    font-weight: 600;
}}
QToolButton#stopBtn:hover {{
    background-color: {tb_stop_hover};
    border-color: {tb_stop_border};
    color: #ffffff;
}}
QToolButton#stopBtn:disabled {{
    background-color: {tb_disabled_bg};
    color: {tb_disabled_fg};
    border-color: {tb_disabled_border};
}}
QPushButton {{
    background-color: {tb_ctrl_bg};
    color: {p.fg_primary};
    border: 1px solid {tb_ctrl_border};
    border-radius: 5px;
    padding: 4px 10px;
}}
QPushButton:hover {{
    background-color: {tb_ctrl_hover};
    border-color: {tb_ctrl_hover_border};
}}
QPushButton:pressed {{
    background-color: {p.bg_selection};
}}
QPushButton:disabled {{
    color: {p.fg_muted};
    border-color: {p.border_subtle};
    background-color: {tb_disabled_bg};
}}
QPushButton#panelBtn {{
    min-height: 24px;
    max-height: 24px;
    padding: 0px 10px;
    border-radius: 5px;
    font-size: 8.5pt;
}}
QPushButton#primaryBtn {{
    background-color: {p.accent};
    color: #ffffff;
    border: 1px solid {tb_build_border};
    font-weight: 600;
}}
QPushButton#primaryBtn:hover {{
    background-color: {p.accent_hover};
}}
QPushButton#dangerBtn {{
    background-color: {p.error_bg};
    color: {p.error};
    border: 1px solid {p.error};
}}
QPushButton#dangerBtn:hover {{
    background-color: {p.error};
    color: #ffffff;
}}
QPushButton#warningBtn {{
    background-color: {p.warning_bg};
    color: {p.warning};
    border: 1px solid {p.warning};
    font-weight: 600;
}}
QPushButton#warningBtn:hover {{
    background-color: {p.warning};
    color: #111111;
}}
QComboBox {{
    background-color: {tb_input_bg};
    color: {p.fg_primary};
    border: 1px solid {tb_ctrl_border};
    border-radius: 6px;
    padding: 0px 24px 0px 9px;
    min-height: 26px;
}}
QComboBox:hover {{
    border-color: {tb_ctrl_hover_border};
}}
QComboBox::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 22px;
    border: none;
    background: transparent;
}}
QComboBox::down-arrow {{
    image: url({chevron});
    width: 12px;
    height: 12px;
}}
QComboBox#toolbarCombo {{
    background-color: {tb_input_bg};
    border: 1px solid {tb_ctrl_border};
    border-radius: 6px;
    font-size: 8.75pt;
}}
QComboBox#toolbarCombo:hover {{
    border-color: {tb_ctrl_hover_border};
}}
QComboBox QAbstractItemView {{
    background-color: {p.bg_sidebar};
    color: {p.fg_primary};
    border: 1px solid {p.border};
    border-radius: 4px;
    padding: 2px;
    selection-background-color: {p.accent};
    selection-color: #ffffff;
}}
QWidget#explorerHeader QToolButton {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 4px;
    padding: 0px;
}}
QWidget#explorerHeader QToolButton:hover {{
    background-color: {p.bg_hover};
    border-color: {p.border_subtle};
}}
QToolButton#tabCloseBtn {{
    background-color: transparent;
    border: none;
    border-radius: 4px;
    padding: 0px;
    margin-left: 4px;
    min-width: 18px;
    max-width: 18px;
    min-height: 18px;
    max-height: 18px;
}}
QToolButton#tabCloseBtn:hover {{
    background-color: {p.error_bg};
}}
QToolButton#breadcrumbCloseBtn {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 4px;
    padding: 0px;
    min-width: 22px;
    max-width: 22px;
    min-height: 22px;
    max-height: 22px;
}}
QToolButton#breadcrumbCloseBtn:hover {{
    background-color: {p.error_bg};
    border-color: {p.error};
}}
QLineEdit {{
    background-color: {tb_input_bg};
    color: {p.fg_primary};
    border: 1px solid {p.border};
    border-radius: 5px;
    padding: 3px 7px;
    selection-background-color: {p.bg_selection};
}}
QLineEdit:focus {{
    border-color: {p.accent};
}}
QSplitter::handle {{
    background-color: {p.border_subtle};
}}
QSplitter::handle:horizontal {{
    width: 2px;
}}
QSplitter::handle:vertical {{
    height: 2px;
}}
QSplitter::handle:hover {{
    background-color: {p.accent};
}}
QTabWidget::pane {{
    border: none;
    background-color: {p.bg_editor};
}}
QTabWidget#sidebarTabs::pane {{
    background-color: {p.bg_sidebar};
    border-right: 1px solid {p.border};
}}
QTabWidget#bottomTabs::pane {{
    background-color: {p.bg_panel};
    border-top: 1px solid {p.border};
}}
QTabBar::tab {{
    background-color: {p.bg_header};
    color: {p.fg_muted};
    border: none;
    border-right: 1px solid {p.border_subtle};
    padding: 6px 12px;
    margin: 0px;
}}
QTabBar::tab:hover {{
    background-color: {p.bg_hover};
    color: {p.fg_primary};
}}
QTabBar::tab:selected {{
    background-color: {p.bg_editor};
    color: {p.fg_primary};
    border-top: 2px solid {p.accent};
}}
QTabWidget#sidebarTabs > QTabBar::tab:selected {{
    background-color: {p.bg_sidebar};
    border-top: 2px solid {p.accent};
}}
QTabWidget#bottomTabs > QTabBar::tab:selected {{
    background-color: {p.bg_panel};
    border-top: 2px solid {p.accent};
}}
QTreeView, QTreeWidget {{
    background-color: {p.bg_sidebar};
    color: {p.fg_primary};
    border: none;
    outline: none;
    alternate-background-color: {p.bg_sidebar};
}}
QTreeView::item, QTreeWidget::item {{
    padding: 2px 4px;
    border-radius: 3px;
}}
QTreeView::item:hover, QTreeWidget::item:hover {{
    background-color: {p.bg_hover};
}}
QTreeView::item:selected, QTreeWidget::item:selected {{
    background-color: {p.bg_selection};
    color: {p.fg_primary};
}}
QHeaderView::section {{
    background-color: {p.bg_header};
    color: {p.fg_secondary};
    border: none;
    border-right: 1px solid {p.border_subtle};
    border-bottom: 1px solid {p.border};
    padding: 4px 8px;
    font-weight: 600;
}}
QPlainTextEdit, QTextEdit, QTextBrowser {{
    background-color: {p.bg_editor};
    color: {p.fg_primary};
    border: none;
    selection-background-color: {p.bg_selection};
}}
QPlainTextEdit#codeEditor {{
    background-color: {editor_bg_qss};
}}
QTextBrowser#outputConsole, QPlainTextEdit#serialConsole, QPlainTextEdit#sdiConsole {{
    background-color: {p.bg_panel};
    color: {p.fg_primary};
}}
QScrollArea, QScrollArea > QWidget, QScrollArea > QWidget > QWidget, QWidget#hardwareBody {{
    background-color: {p.bg_sidebar};
    border: none;
}}
QFrame#card {{
    background-color: {p.bg_card};
    border: 1px solid {p.border};
    border-radius: 6px;
}}
QFrame#card QLabel {{
    background: transparent;
    border: none;
}}
QLabel#cardTitle {{
    color: {p.fg_muted};
    font-weight: 700;
    font-size: 7.75pt;
    letter-spacing: 0.7px;
    background: transparent;
}}
QLabel#hwKey {{
    color: {p.fg_muted};
    font-size: 8.5pt;
    background: transparent;
}}
QLabel#hwVal {{
    color: {p.fg_primary};
    font-size: 8.5pt;
    background: transparent;
}}
QFrame#breadcrumbBar {{
    background-color: {p.bg_editor};
    border-bottom: 1px solid {p.border_subtle};
}}
QFrame#findBar {{
    background-color: {p.bg_header};
    border-bottom: 1px solid {p.border};
}}
QFrame#panelHeader {{
    background-color: {p.bg_sidebar};
    border-bottom: 1px solid {p.border_subtle};
}}
QProgressBar {{
    background-color: {tb_input_bg};
    border: 1px solid {p.border};
    border-radius: 4px;
    min-height: 15px;
    max-height: 15px;
    text-align: center;
    font-size: 8pt;
    font-weight: 600;
    color: {p.fg_primary};
}}
QProgressBar::chunk {{
    background-color: {p.success};
    border-radius: 3px;
}}
QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 0px;
}}
QScrollBar::handle:vertical {{
    background: {p.border};
    min-height: 24px;
    border-radius: 4px;
    margin: 2px;
}}
QScrollBar::handle:vertical:hover {{
    background: {p.fg_muted};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 10px;
    margin: 0px;
}}
QScrollBar::handle:horizontal {{
    background: {p.border};
    min-width: 24px;
    border-radius: 4px;
    margin: 2px;
}}
QScrollBar::handle:horizontal:hover {{
    background: {p.fg_muted};
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0px;
}}
QStatusBar {{
    background-color: {p.bg_statusbar};
    color: {p.fg_statusbar};
    border-top: none;
    font-size: 8.5pt;
}}
QStatusBar QLabel {{
    color: {p.fg_statusbar};
    padding: 0px 8px;
    font-size: 8.5pt;
    background: transparent;
}}
QStatusBar::item {{
    border: none;
}}
"""


def make_swatch_icon(hex_color: str, size: int = 12) -> QIcon:
    pix = QPixmap(QSize(size, size))
    pix.fill(Qt.GlobalColor.transparent)
    pt = QPainter(pix)
    pt.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pt.setPen(QPen(QColor("#ffffff" if QColor(hex_color).lightness() < 120 else "#222222"), 1.0))
    pt.setBrush(QColor(hex_color))
    pt.drawEllipse(QRectF(1.0, 1.0, size - 2.0, size - 2.0))
    pt.end()
    return QIcon(pix)


def make_icon(name: str, color: str = "#d4d4d4", size: int = 16) -> QIcon:
    """Render a crisp vector icon via QPainter so no external asset files are needed."""
    pix = QPixmap(QSize(size, size))
    pix.fill(Qt.GlobalColor.transparent)
    pt = QPainter(pix)
    pt.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    c = QColor(color)
    pen = QPen(c, 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    pt.setPen(pen)
    pt.setBrush(Qt.BrushStyle.NoBrush)

    s = float(size)

    if name == "build":
        path = QPainterPath()
        path.moveTo(s * 0.25, s * 0.20)
        path.lineTo(s * 0.80, s * 0.50)
        path.lineTo(s * 0.25, s * 0.80)
        path.closeSubpath()
        pt.setBrush(c)
        pt.drawPath(path)
    elif name == "flash":
        path = QPainterPath()
        path.moveTo(s * 0.58, s * 0.12)
        path.lineTo(s * 0.22, s * 0.56)
        path.lineTo(s * 0.50, s * 0.56)
        path.lineTo(s * 0.42, s * 0.88)
        path.lineTo(s * 0.78, s * 0.44)
        path.lineTo(s * 0.50, s * 0.44)
        path.closeSubpath()
        pt.setBrush(c)
        pt.drawPath(path)
    elif name == "stop":
        pt.setBrush(c)
        pt.drawRoundedRect(QRectF(s * 0.25, s * 0.25, s * 0.50, s * 0.50), 2, 2)
    elif name == "clean":
        pt.drawLine(QPointF(s * 0.20, s * 0.30), QPointF(s * 0.80, s * 0.30))
        pt.drawLine(QPointF(s * 0.38, s * 0.18), QPointF(s * 0.62, s * 0.18))
        pt.drawRoundedRect(QRectF(s * 0.28, s * 0.30, s * 0.44, s * 0.55), 2, 2)
        pt.drawLine(QPointF(s * 0.43, s * 0.44), QPointF(s * 0.43, s * 0.72))
        pt.drawLine(QPointF(s * 0.57, s * 0.44), QPointF(s * 0.57, s * 0.72))
    elif name == "erase":
        path = QPainterPath()
        path.moveTo(s * 0.22, s * 0.62)
        path.lineTo(s * 0.55, s * 0.22)
        path.lineTo(s * 0.82, s * 0.45)
        path.lineTo(s * 0.50, s * 0.82)
        path.lineTo(s * 0.22, s * 0.82)
        path.closeSubpath()
        pt.drawPath(path)
        pt.drawLine(QPointF(s * 0.18, s * 0.82), QPointF(s * 0.82, s * 0.82))
    elif name == "reset" or name == "refresh":
        pt.drawArc(QRectF(s * 0.18, s * 0.18, s * 0.64, s * 0.64), 40 * 16, 290 * 16)
        pt.drawLine(QPointF(s * 0.78, s * 0.20), QPointF(s * 0.78, s * 0.40))
        pt.drawLine(QPointF(s * 0.78, s * 0.40), QPointF(s * 0.58, s * 0.38))
    elif name == "halt":
        pt.setBrush(c)
        pt.drawRoundedRect(QRectF(s * 0.26, s * 0.22, s * 0.18, s * 0.56), 1.5, 1.5)
        pt.drawRoundedRect(QRectF(s * 0.56, s * 0.22, s * 0.18, s * 0.56), 1.5, 1.5)
    elif name == "folder":
        path = QPainterPath()
        path.moveTo(s * 0.14, s * 0.28)
        path.lineTo(s * 0.42, s * 0.28)
        path.lineTo(s * 0.52, s * 0.38)
        path.lineTo(s * 0.86, s * 0.38)
        path.lineTo(s * 0.86, s * 0.78)
        path.lineTo(s * 0.14, s * 0.78)
        path.closeSubpath()
        pt.drawPath(path)
    elif name == "new_file":
        path = QPainterPath()
        path.moveTo(s * 0.24, s * 0.16)
        path.lineTo(s * 0.62, s * 0.16)
        path.lineTo(s * 0.78, s * 0.32)
        path.lineTo(s * 0.78, s * 0.84)
        path.lineTo(s * 0.24, s * 0.84)
        path.closeSubpath()
        pt.drawPath(path)
        pt.drawLine(QPointF(s * 0.51, s * 0.44), QPointF(s * 0.51, s * 0.70))
        pt.drawLine(QPointF(s * 0.38, s * 0.57), QPointF(s * 0.64, s * 0.57))
    elif name == "new_folder":
        path = QPainterPath()
        path.moveTo(s * 0.14, s * 0.26)
        path.lineTo(s * 0.42, s * 0.26)
        path.lineTo(s * 0.52, s * 0.36)
        path.lineTo(s * 0.86, s * 0.36)
        path.lineTo(s * 0.86, s * 0.78)
        path.lineTo(s * 0.14, s * 0.78)
        path.closeSubpath()
        pt.drawPath(path)
        pt.drawLine(QPointF(s * 0.50, s * 0.46), QPointF(s * 0.50, s * 0.68))
        pt.drawLine(QPointF(s * 0.39, s * 0.57), QPointF(s * 0.61, s * 0.57))
    elif name == "new_project":
        pt.drawRoundedRect(QRectF(s * 0.16, s * 0.16, s * 0.68, s * 0.68), 3, 3)
        pt.drawLine(QPointF(s * 0.50, s * 0.32), QPointF(s * 0.50, s * 0.68))
        pt.drawLine(QPointF(s * 0.32, s * 0.50), QPointF(s * 0.68, s * 0.50))
    elif name == "save":
        pt.drawRoundedRect(QRectF(s * 0.18, s * 0.18, s * 0.64, s * 0.64), 2, 2)
        pt.drawRect(QRectF(s * 0.32, s * 0.18, s * 0.36, s * 0.24))
        pt.drawRect(QRectF(s * 0.30, s * 0.56, s * 0.40, s * 0.26))
    elif name == "theme":
        pt.drawEllipse(QRectF(s * 0.22, s * 0.22, s * 0.56, s * 0.56))
        pt.setBrush(c)
        pt.drawChord(QRectF(s * 0.22, s * 0.22, s * 0.56, s * 0.56), 90 * 16, 180 * 16)
    elif name == "chip":
        pt.drawRoundedRect(QRectF(s * 0.26, s * 0.26, s * 0.48, s * 0.48), 2, 2)
        for pos in (0.36, 0.50, 0.64):
            pt.drawLine(QPointF(s * pos, s * 0.12), QPointF(s * pos, s * 0.26))
            pt.drawLine(QPointF(s * pos, s * 0.74), QPointF(s * pos, s * 0.88))
            pt.drawLine(QPointF(s * 0.12, s * pos), QPointF(s * 0.26, s * pos))
            pt.drawLine(QPointF(s * 0.74, s * pos), QPointF(s * 0.88, s * pos))
    elif name == "serial":
        pt.drawRoundedRect(QRectF(s * 0.16, s * 0.24, s * 0.68, s * 0.52), 2.5, 2.5)
        pt.drawLine(QPointF(s * 0.30, s * 0.44), QPointF(s * 0.42, s * 0.52))
        pt.drawLine(QPointF(s * 0.42, s * 0.52), QPointF(s * 0.30, s * 0.60))
        pt.drawLine(QPointF(s * 0.50, s * 0.60), QPointF(s * 0.68, s * 0.60))
    elif name == "error":
        pt.drawEllipse(QRectF(s * 0.16, s * 0.16, s * 0.68, s * 0.68))
        pt.drawLine(QPointF(s * 0.36, s * 0.36), QPointF(s * 0.64, s * 0.64))
        pt.drawLine(QPointF(s * 0.64, s * 0.36), QPointF(s * 0.36, s * 0.64))
    elif name == "warning":
        path = QPainterPath()
        path.moveTo(s * 0.50, s * 0.16)
        path.lineTo(s * 0.86, s * 0.82)
        path.lineTo(s * 0.14, s * 0.82)
        path.closeSubpath()
        pt.drawPath(path)
        pt.drawLine(QPointF(s * 0.50, s * 0.42), QPointF(s * 0.50, s * 0.62))
        pt.drawPoint(QPointF(s * 0.50, s * 0.72))
    elif name == "link":
        pt.drawRoundedRect(QRectF(s * 0.14, s * 0.36, s * 0.40, s * 0.28), 3, 3)
        pt.drawRoundedRect(QRectF(s * 0.46, s * 0.36, s * 0.40, s * 0.28), 3, 3)
    elif name == "close":
        pen.setWidthF(1.8)
        pt.setPen(pen)
        pt.drawLine(QPointF(s * 0.28, s * 0.28), QPointF(s * 0.72, s * 0.72))
        pt.drawLine(QPointF(s * 0.72, s * 0.28), QPointF(s * 0.28, s * 0.72))
    elif name == "project":
        pt.drawRoundedRect(QRectF(s * 0.16, s * 0.18, s * 0.68, s * 0.64), 2.5, 2.5)
        pt.drawLine(QPointF(s * 0.16, s * 0.42), QPointF(s * 0.84, s * 0.42))
        pt.drawPoint(QPointF(s * 0.30, s * 0.30))
        pt.drawPoint(QPointF(s * 0.44, s * 0.30))
    elif name == "file":
        path = QPainterPath()
        path.moveTo(s * 0.24, s * 0.16)
        path.lineTo(s * 0.60, s * 0.16)
        path.lineTo(s * 0.76, s * 0.32)
        path.lineTo(s * 0.76, s * 0.84)
        path.lineTo(s * 0.24, s * 0.84)
        path.closeSubpath()
        pt.drawPath(path)
        pt.drawLine(QPointF(s * 0.58, s * 0.16), QPointF(s * 0.58, s * 0.32))
        pt.drawLine(QPointF(s * 0.58, s * 0.32), QPointF(s * 0.76, s * 0.32))
    elif name == "close_project":
        path = QPainterPath()
        path.moveTo(s * 0.14, s * 0.26)
        path.lineTo(s * 0.42, s * 0.26)
        path.lineTo(s * 0.52, s * 0.36)
        path.lineTo(s * 0.86, s * 0.36)
        path.lineTo(s * 0.86, s * 0.78)
        path.lineTo(s * 0.14, s * 0.78)
        path.closeSubpath()
        pt.drawPath(path)
        pt.drawLine(QPointF(s * 0.40, s * 0.48), QPointF(s * 0.62, s * 0.70))
        pt.drawLine(QPointF(s * 0.62, s * 0.48), QPointF(s * 0.40, s * 0.70))

    pt.end()
    return QIcon(pix)


def make_icon_set(p: ThemePalette) -> Dict[str, QIcon]:
    fg = p.fg_secondary
    muted = p.fg_muted
    return {
        "build": make_icon("build", "#ffffff"),
        "flash": make_icon("flash", p.success),
        "flash_white": make_icon("flash", "#ffffff"),
        "stop": make_icon("stop", "#ffffff"),
        "stop_muted": make_icon("stop", muted),
        "clean": make_icon("clean", fg),
        "erase": make_icon("erase", p.warning),
        "reset": make_icon("reset", fg),
        "refresh": make_icon("refresh", fg),
        "halt": make_icon("halt", fg),
        "folder": make_icon("folder", p.warning if p.name == "dark" else fg),
        "folder_open": make_icon("folder", fg),
        "new_file": make_icon("new_file", fg),
        "new_folder": make_icon("new_folder", fg),
        "new_project": make_icon("new_project", p.info),
        "close_project": make_icon("close_project", p.error),
        "project": make_icon("project", fg),
        "project_active": make_icon("project", p.accent_hover if p.is_dark else p.accent),
        "file": make_icon("file", muted),
        "close": make_icon("close", fg),
        "close_hover": make_icon("close", p.error),
        "save": make_icon("save", fg),
        "theme": make_icon("theme", fg),
        "chip": make_icon("chip", p.info),
        "serial": make_icon("serial", fg),
        "error": make_icon("error", p.error),
        "warning": make_icon("warning", p.warning),
        "link": make_icon("link", fg),
        "link_white": make_icon("link", "#ffffff"),
    }

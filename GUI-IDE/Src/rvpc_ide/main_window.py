"""Main window assembling the PySide6 RVPC IDE."""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional

from PySide6.QtCore import QSize, QThread, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QActionGroup, QCloseEvent, QIcon, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QSizePolicy,
    QSplitter,
    QStatusBar,
    QTabWidget,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import APP_NAME, APP_ORG, APP_VERSION
from .config import AppSettings, load_settings, save_settings
from .editor import EditorContainer
from .explorer import WorkspaceExplorer
from .hardware import HardwarePanel
from .matrix_rain import MatrixRainEngine
from .runner import OutputPanel, ProblemsPanel, TaskRunner, TaskStep
from .serial_panel import SdiDebugWidget, SerialMonitorWidget
from .theme import (
    THEME_LIST,
    ThemePalette,
    build_stylesheet,
    get_palette,
    make_icon_set,
    make_swatch_icon,
)
from .tools import (
    HardwareStatus,
    ToolPaths,
    discover_projects,
    find_project_root,
    parse_platformio_envs,
    probe_hardware,
    resolve_tools,
    switch_arm_to_riscv,
)
from .wizard import NewProjectDialog, safe_parent_dir_for_new_project


class _HardwareProbeWorker(QThread):
    completed = Signal(object)  # HardwareStatus

    def __init__(self, tools: ToolPaths, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._tools = tools

    def run(self) -> None:  # noqa: N802
        self.completed.emit(probe_hardware(self._tools))


class _ModeSwitchWorker(QThread):
    completed = Signal(bool, str)

    def __init__(self, tools: ToolPaths, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._tools = tools

    def run(self) -> None:  # noqa: N802
        ok, msg = switch_arm_to_riscv(self._tools)
        if ok:
            time.sleep(1.5)  # allow USB re-enumeration to 1A86:8010
        self.completed.emit(ok, msg)


class MainWindow(QMainWindow):
    def __init__(self, initial_workspace: Optional[str] = None, auto_probe: bool = True) -> None:
        super().__init__()
        self.settings: AppSettings = load_settings()
        self.tools: ToolPaths = resolve_tools()
        self._palette: ThemePalette = get_palette(self.settings.theme)
        self._icons: Dict[str, QIcon] = make_icon_set(self._palette)
        self.rain_engine = MatrixRainEngine(self)
        self._theme_actions: Dict[str, QAction] = {}
        self._tb_theme_actions: Dict[str, QAction] = {}

        self._active_project_dir = ""
        self._active_env = ""
        self._pending_flash_after_probe = False
        self._probe_worker: Optional[_HardwareProbeWorker] = None
        self._switch_worker: Optional[_ModeSwitchWorker] = None
        self._last_hw_status = HardwareStatus()
        self._recent_menu_actions: List[QAction] = []

        self.setWindowTitle(f"{APP_NAME} {APP_VERSION}")
        self.setWindowIcon(self._icons["chip"])
        self.resize(self.settings.window_width, self.settings.window_height)
        if self.settings.window_x >= 0 and self.settings.window_y >= 0:
            self.move(self.settings.window_x, self.settings.window_y)

        self.runner = TaskRunner(self)
        self.runner.logLine.connect(self._on_task_log)
        self.runner.diagnosticFound.connect(self._on_diagnostic)
        self.runner.memoryUsage.connect(self._on_memory_usage)
        self.runner.taskStarted.connect(self._on_task_started)
        self.runner.taskFinished.connect(self._on_task_finished)

        self._build_ui()
        self._build_menus()
        self._apply_theme(self.settings.theme)

        # Pick initial workspace / restore open projects
        default_ws = str(Path(__file__).resolve().parent.parent.parent / "Workspace")
        if initial_workspace and os.path.isdir(initial_workspace):
            self.open_workspace(initial_workspace)
        else:
            saved_projects = [p for p in self.settings.open_projects if os.path.isdir(p)]
            if saved_projects:
                self.explorer.set_projects(saved_projects)
                self._refresh_projects()
            else:
                ws = self.settings.last_workspace or default_ws
                if not os.path.isdir(ws):
                    ws = default_ws if os.path.isdir(default_ws) else os.getcwd()
                self.open_workspace(ws)

        # Restore splitters
        if len(self.settings.h_splitter_sizes) == 2:
            self.h_splitter.setSizes(self.settings.h_splitter_sizes)
        if len(self.settings.v_splitter_sizes) == 2:
            self.v_splitter.setSizes(self.settings.v_splitter_sizes)

        self.output_panel.append_line(f"{APP_NAME} {APP_VERSION} ready.", "header")
        self.output_panel.append_line(
            f"Tools: pio={'OK' if self.tools.pio_available else 'MISSING'} | "
            f"wlink={'OK' if self.tools.wlink_exe else 'N/A'} | "
            f"minichlink={'OK' if self.tools.minichlink_exe else 'N/A'}",
            "dim",
        )

        if auto_probe:
            QTimer.singleShot(350, self.check_connection)

    def _tb_label(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setObjectName("toolbarLabel")
        return lbl

    def _tb_sep(self) -> QFrame:
        sep = QFrame()
        sep.setObjectName("toolbarSep")
        sep.setFrameShape(QFrame.Shape.VLine)
        sep.setFixedWidth(1)
        sep.setFixedHeight(20)
        return sep

    # ---------------- UI construction ----------------
    def _build_ui(self) -> None:
        # Top Toolbar
        self.toolbar = QToolBar("Main Toolbar")
        self.toolbar.setObjectName("mainToolbar")
        self.toolbar.setMovable(False)
        self.toolbar.setIconSize(QSize(14, 14))
        self.toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.toolbar)

        self.toolbar.addWidget(self._tb_label("Project"))
        self.project_combo = QComboBox()
        self.project_combo.setObjectName("toolbarCombo")
        self.project_combo.setMinimumWidth(165)
        self.project_combo.setMaximumWidth(260)
        self.project_combo.setFixedHeight(28)
        self.project_combo.currentIndexChanged.connect(self._on_project_combo_changed)
        self.toolbar.addWidget(self.project_combo)

        self.toolbar.addWidget(self._tb_label("Env"))
        self.env_combo = QComboBox()
        self.env_combo.setObjectName("toolbarCombo")
        self.env_combo.setMinimumWidth(100)
        self.env_combo.setMaximumWidth(165)
        self.env_combo.setFixedHeight(28)
        self.env_combo.currentTextChanged.connect(self._on_env_changed)
        self.toolbar.addWidget(self.env_combo)

        self.toolbar.addWidget(self._tb_label("Upload"))
        self.tb_proto_combo = QComboBox()
        self.tb_proto_combo.setObjectName("toolbarCombo")
        self.tb_proto_combo.setMinimumWidth(108)
        self.tb_proto_combo.setFixedHeight(28)
        self.tb_proto_combo.addItem("wlink", "wlink")
        self.tb_proto_combo.addItem("minichlink", "minichlink")
        self.tb_proto_combo.addItem("PIO default", "pio")
        idx = self.tb_proto_combo.findData(self.settings.upload_protocol)
        if idx >= 0:
            self.tb_proto_combo.setCurrentIndex(idx)
        self.tb_proto_combo.currentIndexChanged.connect(
            lambda: self.set_upload_protocol(self.tb_proto_combo.currentData())
        )
        self.toolbar.addWidget(self.tb_proto_combo)

        self.toolbar.addWidget(self._tb_sep())

        self.btn_build = self._tb_button("Build", "build", "Compile project (F7)", "buildBtn")
        self.btn_flash = self._tb_button("Flash", "flash_white", "Build & upload firmware (F5)", "flashBtn")
        self.btn_clean = self._tb_button("Clean", "clean", "Clean build artifacts")
        self.btn_stop = self._tb_button("Stop", "stop_muted", "Stop running task (Shift+F5)", "stopBtn")
        self.btn_stop.setEnabled(False)

        self.btn_build.clicked.connect(self.action_build)
        self.btn_flash.clicked.connect(self.action_flash)
        self.btn_clean.clicked.connect(self.action_clean)
        self.btn_stop.clicked.connect(self.runner.stop)

        self.toolbar.addWidget(self.btn_build)
        self.toolbar.addWidget(self.btn_flash)
        self.toolbar.addWidget(self.btn_clean)
        self.toolbar.addWidget(self.btn_stop)

        self.toolbar.addWidget(self._tb_sep())

        self.btn_erase = self._tb_button("Erase", "erase", "Erase CH32V003 flash")
        self.btn_reset = self._tb_button("Reset", "reset", "Reset CH32V003")
        self.btn_erase.clicked.connect(lambda: self.action_chip("erase"))
        self.btn_reset.clicked.connect(lambda: self.action_chip("reset"))
        self.toolbar.addWidget(self.btn_erase)
        self.toolbar.addWidget(self.btn_reset)

        # Spacer pushing status button & theme toggle to the right
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.toolbar.addWidget(spacer)

        self.btn_hw_pill = QToolButton()
        self.btn_hw_pill.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.btn_hw_pill.setFixedHeight(28)
        self.btn_hw_pill.setText("● Unknown")
        self.btn_hw_pill.setToolTip("Click to check WCH-LinkE & CH32V003 connection")
        self.btn_hw_pill.clicked.connect(self.check_connection)
        self.toolbar.addWidget(self.btn_hw_pill)

        self.btn_theme = QToolButton()
        self.btn_theme.setObjectName("themeBtn")
        self.btn_theme.setIcon(self._icons["theme"])
        self.btn_theme.setIconSize(QSize(15, 15))
        self.btn_theme.setToolTip("Choose Theme (Dark+, Light, Matrix Rain, Cyberpunk, Amber...)")
        self.btn_theme.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        self.btn_theme.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.btn_theme.setFixedSize(28, 28)
        self.theme_popup_menu = QMenu(self)
        self.btn_theme.setMenu(self.theme_popup_menu)
        self.toolbar.addWidget(self.btn_theme)

        # Central Layout
        central = QWidget()
        self.setCentralWidget(central)
        c_layout = QVBoxLayout(central)
        c_layout.setContentsMargins(0, 0, 0, 0)
        c_layout.setSpacing(0)

        self.h_splitter = QSplitter(Qt.Orientation.Horizontal)
        c_layout.addWidget(self.h_splitter, 1)

        # Left Sidebar Tabs
        self.sidebar_tabs = QTabWidget()
        self.sidebar_tabs.setObjectName("sidebarTabs")
        self.sidebar_tabs.setMinimumWidth(220)

        self.explorer = WorkspaceExplorer(self._icons)
        self.explorer.fileActivated.connect(self._on_file_activated)
        self.explorer.closeFileRequested.connect(self.editor_close_file)
        self.explorer.closeFilesUnderRequested.connect(self.editor_close_files_under)
        self.explorer.closeProjectRequested.connect(self.close_project)
        self.explorer.openWorkspaceRequested.connect(self.dialog_open_workspace)
        self.explorer.addProjectRequested.connect(self.dialog_add_project)
        self.explorer.newProjectRequested.connect(self.dialog_new_project)
        self.explorer.projectSelected.connect(self.set_active_project)
        self.explorer.fileRenamed.connect(self._on_file_renamed)
        self.explorer.pathDeleted.connect(self._on_path_deleted)
        self.explorer.projectsChanged.connect(lambda _ps: self._refresh_projects())

        self.hardware_panel = HardwarePanel(
            palette=self._palette,
            icons=self._icons,
            initial_protocol=self.settings.upload_protocol,
            initial_speed=self.settings.swio_speed,
        )
        self.hardware_panel.checkRequested.connect(self.check_connection)
        self.hardware_panel.switchModeRequested.connect(self.action_switch_riscv)
        self.hardware_panel.chipActionRequested.connect(self.action_chip)
        self.hardware_panel.protocolChanged.connect(self.set_upload_protocol)
        self.hardware_panel.speedChanged.connect(self._on_speed_changed)

        self.sidebar_tabs.addTab(self.explorer, "Explorer")
        self.sidebar_tabs.addTab(self.hardware_panel, "Hardware")
        self.h_splitter.addWidget(self.sidebar_tabs)

        # Right Vertical Splitter (Editor + Bottom Panels)
        self.v_splitter = QSplitter(Qt.Orientation.Vertical)
        self.h_splitter.addWidget(self.v_splitter)
        self.h_splitter.setStretchFactor(0, 0)
        self.h_splitter.setStretchFactor(1, 1)

        self.editor = EditorContainer(
            palette=self._palette,
            icons=self._icons,
            font_family=self.settings.font_family,
            font_size=self.settings.font_size,
            tab_width=self.settings.tab_width,
        )
        self.editor.set_rain_engine(self.rain_engine)
        self.editor.activeFileChanged.connect(self._on_active_file_changed)
        self.editor.openFilesChanged.connect(self.explorer.set_open_files)
        self.editor.cursorInfoChanged.connect(self._on_cursor_info)
        self.editor.fileSaved.connect(lambda p: self.output_panel.append_line(f"Saved: {p}", "dim"))
        self.editor.zoomRequested.connect(self._zoom_editor)
        self.v_splitter.addWidget(self.editor)

        # Bottom Tabs
        self.bottom_tabs = QTabWidget()
        self.bottom_tabs.setObjectName("bottomTabs")
        self.bottom_tabs.setMinimumHeight(140)

        self.output_panel = OutputPanel(self._palette)
        self.output_panel.linkClicked.connect(self._jump_to_diagnostic)

        self.problems_panel = ProblemsPanel(self._icons)
        self.problems_panel.problemActivated.connect(self._jump_to_diagnostic)
        self.problems_panel.countChanged.connect(self._update_problems_tab_title)

        self.serial_panel = SerialMonitorWidget(initial_baud=self.settings.serial_baud)
        self.sdi_panel = SdiDebugWidget(self.tools)

        self.bottom_tabs.addTab(self.output_panel, "Build Output")
        self.bottom_tabs.addTab(self.problems_panel, "Problems (0)")
        self.bottom_tabs.addTab(self.serial_panel, "Serial Monitor")
        self.bottom_tabs.addTab(self.sdi_panel, "SDI Debug")

        self.v_splitter.addWidget(self.bottom_tabs)
        self.v_splitter.setStretchFactor(0, 3)
        self.v_splitter.setStretchFactor(1, 1)

        # Status Bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

        self.sb_project = QLabel("No project")
        self.sb_cursor = QLabel("Ln 1, Col 1")
        self.sb_encoding = QLabel(f"UTF-8  •  Spaces: {self.settings.tab_width}")
        self.sb_memory = QLabel("RAM: —  |  Flash: —")
        self.sb_hw = QLabel("WCH-LinkE: Unknown")

        self.status_bar.addWidget(self.sb_project)
        self.status_bar.addPermanentWidget(self.sb_memory)
        self.status_bar.addPermanentWidget(self.sb_cursor)
        self.status_bar.addPermanentWidget(self.sb_encoding)
        self.status_bar.addPermanentWidget(self.sb_hw)

    def _tb_button(self, text: str, icon_name: str, tooltip: str, obj_name: str = "") -> QToolButton:
        b = QToolButton()
        b.setText(text)
        b.setIcon(self._icons[icon_name])
        b.setIconSize(QSize(14, 14))
        b.setToolTip(tooltip)
        b.setFixedHeight(28)
        b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        if obj_name:
            b.setObjectName(obj_name)
        return b

    def _build_menus(self) -> None:
        mb = self.menuBar()

        # File
        m_file = mb.addMenu("&File")
        self._add_action(m_file, "New RVPC Project...", self.dialog_new_project, "Ctrl+Shift+N")
        self._add_action(m_file, "Add Project / Folder...", self.dialog_add_project)
        self._add_action(m_file, "Open Workspace...", self.dialog_open_workspace, "Ctrl+Shift+O")
        self.recent_menu = m_file.addMenu("Recent Workspaces")
        self._rebuild_recent_menu()
        self._add_action(m_file, "Open File...", self.dialog_open_file, "Ctrl+O")
        m_file.addSeparator()
        self._add_action(m_file, "Save", self.editor.save_active, "Ctrl+S")
        self._add_action(m_file, "Save All", self.editor.save_all, "Ctrl+Shift+S")
        m_file.addSeparator()
        self._add_action(m_file, "Close File", self.editor.close_current_tab, "Ctrl+W")
        self._add_action(m_file, "Close All Files", self.editor.close_all_tabs)
        self._add_action(m_file, "Close Active Project", lambda: self.close_project(self._active_project_dir))
        self._add_action(m_file, "Close All Projects", self.close_all_projects)
        m_file.addSeparator()
        self._add_action(m_file, "Exit", self.close, "Ctrl+Q")

        # Edit
        m_edit = mb.addMenu("&Edit")
        self._add_action(m_edit, "Undo", lambda: self._ed_call("undo"), "Ctrl+Z")
        self._add_action(m_edit, "Redo", lambda: self._ed_call("redo"), "Ctrl+Y")
        m_edit.addSeparator()
        self._add_action(m_edit, "Find...", lambda: self.editor.find_bar.open_find(False), "Ctrl+F")
        self._add_action(m_edit, "Replace...", lambda: self.editor.find_bar.open_find(True), "Ctrl+H")
        self._add_action(m_edit, "Go to Line...", self.editor.goto_line_dialog, "Ctrl+G")
        self._add_action(m_edit, "Toggle Comment", lambda: self._ed_call("toggle_comment"))

        # Build
        m_build = mb.addMenu("&Build")
        self._add_action(m_build, "Build", self.action_build, "F7")
        self._add_action(m_build, "Build & Flash", self.action_flash, "F5")
        self._add_action(m_build, "Clean", self.action_clean)
        self._add_action(m_build, "Stop Task", self.runner.stop, "Shift+F5")
        m_build.addSeparator()
        self._add_action(m_build, "Install / Update PlatformIO", self.action_setup_pio)

        # Hardware
        m_hw = mb.addMenu("&Hardware")
        self._add_action(m_hw, "Check Connection", self.check_connection)
        self._add_action(m_hw, "Switch ARM → RISC-V Mode", self.action_switch_riscv)
        m_hw.addSeparator()
        self._add_action(m_hw, "Erase Flash", lambda: self.action_chip("erase"))
        self._add_action(m_hw, "Reset Chip", lambda: self.action_chip("reset"))
        self._add_action(m_hw, "Halt", lambda: self.action_chip("halt"))
        self._add_action(m_hw, "Resume", lambda: self.action_chip("resume"))
        self._add_action(m_hw, "Unprotect Flash", lambda: self.action_chip("unprotect"))

        # View
        m_view = mb.addMenu("&View")
        self._add_action(m_view, "Toggle Sidebar", self._toggle_sidebar, "Ctrl+B")
        self._add_action(m_view, "Toggle Bottom Panel", self._toggle_bottom, "Ctrl+J")
        self.act_hidden = QAction("Show Hidden Files", self, checkable=True)
        self.act_hidden.setChecked(self.settings.show_hidden)
        self.act_hidden.toggled.connect(self._toggle_hidden)
        m_view.addAction(self.act_hidden)
        m_view.addSeparator()
        self.theme_menu = m_view.addMenu("Theme")
        self._theme_group = QActionGroup(self)
        self._theme_group.setExclusive(True)
        self._tb_theme_group = QActionGroup(self)
        self._tb_theme_group.setExclusive(True)
        for t in THEME_LIST:
            sw = make_swatch_icon(t.swatch)
            act_m = QAction(sw, t.display_name, self, checkable=True)
            act_m.triggered.connect(lambda _=False, name=t.name: self._apply_theme(name))
            self._theme_group.addAction(act_m)
            self.theme_menu.addAction(act_m)
            self._theme_actions[t.name] = act_m

            act_tb = QAction(sw, t.display_name, self, checkable=True)
            act_tb.triggered.connect(lambda _=False, name=t.name: self._apply_theme(name))
            self._tb_theme_group.addAction(act_tb)
            self.theme_popup_menu.addAction(act_tb)
            self._tb_theme_actions[t.name] = act_tb

        self.theme_popup_menu.addSeparator()
        self.act_matrix_rain = QAction("Matrix Rain Animation", self, checkable=True)
        self.act_matrix_rain.setChecked(self.settings.matrix_rain_enabled)
        self.act_matrix_rain.toggled.connect(self._toggle_matrix_rain)
        m_view.addAction(self.act_matrix_rain)
        self.theme_popup_menu.addAction(self.act_matrix_rain)

        self._add_action(m_view, "Cycle Next Theme", self.toggle_theme)
        self._add_action(m_view, "Zoom In", lambda: self._zoom_editor(1), "Ctrl+=")
        self._add_action(m_view, "Zoom Out", lambda: self._zoom_editor(-1), "Ctrl+-")
        self._add_action(m_view, "Reset Zoom", lambda: self._set_editor_font_size(11), "Ctrl+0")

        # Help
        m_help = mb.addMenu("&Help")
        self._add_action(m_help, "RVPC Wiring Guide", self._show_wiring_dialog)
        self._add_action(m_help, "About RVPC IDE", self._show_about_dialog)

    def _add_action(self, menu, text: str, slot, shortcut: str = "") -> QAction:
        act = QAction(text, self)
        if shortcut:
            act.setShortcut(QKeySequence(shortcut))
        act.triggered.connect(slot)
        menu.addAction(act)
        return act

    def _ed_call(self, method: str) -> None:
        ed = self.editor.active_editor()
        if ed and hasattr(ed, method):
            getattr(ed, method)()

    def _rebuild_recent_menu(self) -> None:
        self.recent_menu.clear()
        self._recent_menu_actions.clear()
        valid = [p for p in self.settings.recent_workspaces if os.path.isdir(p)]
        if not valid:
            empty = QAction("(Empty)", self)
            empty.setEnabled(False)
            self.recent_menu.addAction(empty)
            return
        for path in valid:
            act = QAction(path, self)
            act.triggered.connect(lambda _=False, p=path: self.open_workspace(p))
            self.recent_menu.addAction(act)
            self._recent_menu_actions.append(act)

    # ---------------- Theme ----------------
    def _apply_theme(self, theme_name: str) -> None:
        self._palette = get_palette(theme_name)
        self.settings.theme = self._palette.name
        self._icons = make_icon_set(self._palette)

        # Toggle Matrix rain engine BEFORE repainting editor/welcome canvas
        rain_on = (self._palette.name == "matrix" and self.settings.matrix_rain_enabled)
        self.rain_engine.set_enabled(rain_on)

        app = QApplication.instance()
        if app:
            app.setStyleSheet(build_stylesheet(self._palette))

        self.btn_build.setIcon(self._icons["build"])
        self.btn_flash.setIcon(self._icons["flash_white"])
        self.btn_clean.setIcon(self._icons["clean"])
        self.btn_stop.setIcon(self._icons["stop"] if self.btn_stop.isEnabled() else self._icons["stop_muted"])
        self.btn_erase.setIcon(self._icons["erase"])
        self.btn_reset.setIcon(self._icons["reset"])
        self.btn_theme.setIcon(self._icons["theme"])
        self.setWindowIcon(self._icons["chip"])

        if self._palette.name in self._theme_actions:
            self._theme_actions[self._palette.name].setChecked(True)
        if self._palette.name in self._tb_theme_actions:
            self._tb_theme_actions[self._palette.name].setChecked(True)

        self.explorer.update_icons(self._icons)
        self.editor.set_palette(self._palette, self._icons)
        self.hardware_panel.set_palette(self._palette, self._icons)
        self.output_panel.set_palette(self._palette)
        self.problems_panel.update_icons(self._icons)
        self._update_hw_pill(self._last_hw_status)

    def _toggle_matrix_rain(self, enabled: bool) -> None:
        self.settings.matrix_rain_enabled = enabled
        self.rain_engine.set_enabled(self._palette.name == "matrix" and enabled)

    def toggle_theme(self) -> None:
        names = [t.name for t in THEME_LIST]
        cur = names.index(self._palette.name) if self._palette.name in names else 0
        self._apply_theme(names[(cur + 1) % len(names)])

    def _zoom_editor(self, delta: int) -> None:
        self._set_editor_font_size(self.settings.font_size + delta)

    def _set_editor_font_size(self, size: int) -> None:
        size = max(7, min(32, size))
        self.settings.font_size = size
        self.editor.set_editor_font(self.settings.font_family, size)

    def _toggle_sidebar(self) -> None:
        self.sidebar_tabs.setVisible(not self.sidebar_tabs.isVisible())

    def _toggle_bottom(self) -> None:
        self.bottom_tabs.setVisible(not self.bottom_tabs.isVisible())

    def _toggle_hidden(self, show: bool) -> None:
        self.settings.show_hidden = show
        self.explorer.set_show_hidden(show)

    # ---------------- Workspace & Project ----------------
    def open_workspace(self, path: str) -> None:
        if not path or not os.path.isdir(path):
            return
        norm = os.path.normpath(os.path.abspath(path))
        self.explorer.set_workspace(norm)
        self.settings.add_recent_workspace(norm)
        self._rebuild_recent_menu()
        self._refresh_projects()
        self.setWindowTitle(f"{os.path.basename(norm)} — {APP_NAME} {APP_VERSION}")

    def _refresh_projects(self, _unused: str = "") -> None:
        # Build project list from Explorer top-level project nodes (plus discover inside non-project folders)
        projects: List[str] = []
        seen: set[str] = set()
        for entry in self.explorer.projects():
            if os.path.isfile(os.path.join(entry, "platformio.ini")):
                nc = os.path.normcase(entry)
                if nc not in seen:
                    seen.add(nc)
                    projects.append(entry)
            else:
                for p in discover_projects(entry, max_depth=2):
                    nc = os.path.normcase(p)
                    if nc not in seen:
                        seen.add(nc)
                        projects.append(p)

        prev = self._active_project_dir
        self.project_combo.blockSignals(True)
        self.project_combo.clear()
        if not projects:
            self.project_combo.addItem("(No PlatformIO project)", "")
            self._active_project_dir = ""
        else:
            for p in projects:
                self.project_combo.addItem(os.path.basename(p), p)
                self.project_combo.setItemData(self.project_combo.count() - 1, p, Qt.ItemDataRole.ToolTipRole)
            pick = prev if prev in projects else projects[0]
            self.project_combo.setCurrentIndex(projects.index(pick))
            self._active_project_dir = pick
        self.project_combo.blockSignals(False)
        self.explorer.set_active_project(self._active_project_dir)
        self._load_envs_for_project(self._active_project_dir)

    def editor_close_file(self, path: str) -> None:
        self.editor.close_file(path)

    def editor_close_files_under(self, folder_path: str) -> None:
        self.editor.close_files_under(folder_path)

    def close_project(self, project_dir: str) -> None:
        if not project_dir:
            return
        if not self.editor.close_files_under(project_dir):
            return
        self.explorer.remove_project(project_dir)
        self._refresh_projects()
        self.output_panel.append_line(f"Closed project: {os.path.basename(project_dir)}", "dim")

    def close_all_projects(self) -> None:
        if not self.editor.close_all_tabs():
            return
        self.explorer.clear_projects()
        self._refresh_projects()
        self.output_panel.append_line("Closed all projects.", "dim")

    def _load_envs_for_project(self, project_dir: str) -> None:
        self.env_combo.blockSignals(True)
        self.env_combo.clear()
        if project_dir:
            info = parse_platformio_envs(project_dir)
            for e in info.envs:
                self.env_combo.addItem(e, e)
            if info.default_env:
                idx = self.env_combo.findData(info.default_env)
                if idx >= 0:
                    self.env_combo.setCurrentIndex(idx)
            self._active_env = self.env_combo.currentText()
        else:
            self._active_env = ""
        self.env_combo.blockSignals(False)
        self._update_sb_project()

    def _update_sb_project(self) -> None:
        if self._active_project_dir:
            name = os.path.basename(self._active_project_dir)
            env_part = f" [{self._active_env}]" if self._active_env else ""
            self.sb_project.setText(f"Project: {name}{env_part}")
        else:
            self.sb_project.setText("No active project")

    def set_active_project(self, project_dir: str) -> None:
        if not project_dir:
            return
        norm = os.path.normpath(os.path.abspath(project_dir))
        idx = self.project_combo.findData(norm)
        if idx == -1:
            self.project_combo.blockSignals(True)
            if self.project_combo.count() == 1 and self.project_combo.itemData(0) == "":
                self.project_combo.clear()
            self.project_combo.addItem(os.path.basename(norm), norm)
            idx = self.project_combo.count() - 1
            self.project_combo.blockSignals(False)
        self.project_combo.setCurrentIndex(idx)
        self._active_project_dir = norm
        self.explorer.set_active_project(norm)
        self._load_envs_for_project(norm)

    def _on_project_combo_changed(self, _idx: int) -> None:
        p = self.project_combo.currentData() or ""
        self._active_project_dir = p
        self.explorer.set_active_project(p)
        self._load_envs_for_project(p)

    def _on_env_changed(self, env: str) -> None:
        self._active_env = env
        self._update_sb_project()

    def set_upload_protocol(self, proto: str) -> None:
        if proto not in ("wlink", "minichlink", "pio"):
            return
        self.settings.upload_protocol = proto
        if self.tb_proto_combo.currentData() != proto:
            self.tb_proto_combo.blockSignals(True)
            idx = self.tb_proto_combo.findData(proto)
            if idx >= 0:
                self.tb_proto_combo.setCurrentIndex(idx)
            self.tb_proto_combo.blockSignals(False)
        self.hardware_panel.sync_protocol(proto)

    def _on_speed_changed(self, speed: str) -> None:
        if speed in ("high", "medium", "low"):
            self.settings.swio_speed = speed

    def _on_file_activated(self, path: str) -> None:
        self.editor.open_file(path)

    def _on_active_file_changed(self, path: str) -> None:
        if path:
            proj = find_project_root(path)
            if proj and proj != self._active_project_dir:
                self.set_active_project(proj)

    def _on_file_renamed(self, old_path: str, new_path: str) -> None:
        self.editor.rename_open_file(old_path, new_path)

    def _on_path_deleted(self, deleted_path: str) -> None:
        self.editor.close_deleted_path(deleted_path)

    def _on_cursor_info(self, line: int, col: int, sel: int) -> None:
        if sel > 0:
            self.sb_cursor.setText(f"Ln {line}, Col {col} ({sel} sel)")
        else:
            self.sb_cursor.setText(f"Ln {line}, Col {col}")

    def _jump_to_diagnostic(self, filepath: str, line: int, col: int) -> None:
        if not os.path.isabs(filepath) and self._active_project_dir:
            filepath = os.path.normpath(os.path.join(self._active_project_dir, filepath))
        if os.path.isfile(filepath):
            self.editor.jump_to(filepath, line, col)

    def _update_problems_tab_title(self, errors: int, warnings: int) -> None:
        total = errors + warnings
        idx = self.bottom_tabs.indexOf(self.problems_panel)
        if idx != -1:
            self.bottom_tabs.setTabText(idx, f"Problems ({total})")

    # ---------------- Dialogs ----------------
    def dialog_open_workspace(self) -> None:
        chosen = QFileDialog.getExistingDirectory(
            self, "Open Workspace Folder", self.explorer.workspace_dir()
        )
        if chosen:
            self.open_workspace(chosen)

    def dialog_add_project(self) -> None:
        start_dir = safe_parent_dir_for_new_project(self.explorer.workspace_dir())
        chosen = QFileDialog.getExistingDirectory(self, "Add Project or Folder", start_dir)
        if not chosen:
            return
        norm = os.path.normpath(os.path.abspath(chosen))
        self.explorer.add_project(norm, expand=True)
        self._refresh_projects()
        if os.path.isfile(os.path.join(norm, "platformio.ini")):
            self.set_active_project(norm)

    def dialog_open_file(self) -> None:
        chosen, _ = QFileDialog.getOpenFileName(
            self, "Open File", self.explorer.workspace_dir()
        )
        if chosen:
            self.editor.open_file(chosen)

    def dialog_new_project(self) -> None:
        default_ws = str(Path(__file__).resolve().parent.parent.parent / "Workspace")
        safe_dir = safe_parent_dir_for_new_project(
            self._active_project_dir or self.explorer.workspace_dir(),
            fallback_dir=default_ws,
        )
        dlg = NewProjectDialog(
            default_dir=safe_dir,
            default_protocol=self.settings.upload_protocol,
            parent=self,
        )
        if dlg.exec() == NewProjectDialog.DialogCode.Accepted and dlg.created_project_dir:
            proj = dlg.created_project_dir
            self.explorer.add_project(proj, expand=True)
            self._refresh_projects()
            self.set_active_project(proj)
            main_c = os.path.join(proj, "src", "main.c")
            if os.path.isfile(main_c):
                self.editor.open_file(main_c)
            self.output_panel.append_line(f"Created project: {proj}", "success")

    # ---------------- Tool refresh ----------------
    def refresh_tools(self) -> None:
        self.tools = resolve_tools()
        if hasattr(self, "sdi_panel"):
            self.sdi_panel._tools = self.tools

    # ---------------- Hardware probing ----------------
    def check_connection(self) -> None:
        if self._probe_worker is not None and self._probe_worker.isRunning():
            return
        self.refresh_tools()
        self.hardware_panel.set_checking()
        self.btn_hw_pill.setText("● Checking...")
        p = self._palette
        self.btn_hw_pill.setStyleSheet(
            f"color: {p.warning}; background-color: {p.warning_bg}; "
            f"border: 1px solid {p.warning}; border-radius: 6px; padding: 0px 10px; "
            "font-weight: 600; font-size: 8.5pt;"
        )
        self.sb_hw.setText("WCH-LinkE: Checking...")
        self._probe_worker = _HardwareProbeWorker(self.tools, self)
        self._probe_worker.completed.connect(self._on_probe_completed)
        self._probe_worker.start()

    def _update_hw_pill(self, status: HardwareStatus) -> None:
        p = self._palette
        if status.state == "CONNECTED":
            fg, bg, text = p.success, p.success_bg, f"● {status.chip_name or 'Connected'}"
        elif status.state in ("ARM_MODE", "DRIVER_MISSING", "PERMISSION_DENIED", "NO_TARGET"):
            fg, bg, text = p.warning, p.warning_bg, f"● {status.summary}"
        else:
            fg, bg, text = p.error, p.error_bg, "● Disconnected"
        self.btn_hw_pill.setText(text)
        self.btn_hw_pill.setStyleSheet(
            f"color: {fg}; background-color: {bg}; border: 1px solid {fg}; "
            "border-radius: 6px; padding: 0px 10px; font-weight: 600; font-size: 8.5pt;"
        )
        self.sb_hw.setText(f"WCH-LinkE: {status.summary}")

    def _on_probe_completed(self, status: HardwareStatus) -> None:
        self._last_hw_status = status
        self.hardware_panel.update_status(status)
        self._update_hw_pill(status)
        self.serial_panel.refresh_ports()

        if self._pending_flash_after_probe:
            self._pending_flash_after_probe = False
            if status.state == "CONNECTED":
                self._execute_flash()
            else:
                self.bottom_tabs.setCurrentWidget(self.output_panel)
                self.output_panel.append_line(
                    f"Flash cancelled: {status.summary}. {status.detail}", "error"
                )
                if status.state in ("ARM_MODE", "DRIVER_MISSING", "PERMISSION_DENIED"):
                    self.sidebar_tabs.setCurrentWidget(self.hardware_panel)

    def action_switch_riscv(self) -> None:
        if self._switch_worker is not None and self._switch_worker.isRunning():
            return
        self.bottom_tabs.setCurrentWidget(self.output_panel)
        self.output_panel.append_line("Switching WCH-LinkE from ARM (1A86:8012) to RISC-V (1A86:8010)...", "header")
        self._switch_worker = _ModeSwitchWorker(self.tools, self)
        self._switch_worker.completed.connect(self._on_switch_completed)
        self._switch_worker.start()

    def _on_switch_completed(self, ok: bool, msg: str) -> None:
        self.output_panel.append_line(msg, "success" if ok else "error")
        self.check_connection()

    # ---------------- Build / Flash / Chip actions ----------------
    def _require_project(self) -> Optional[str]:
        proj = self._active_project_dir
        if not proj or not os.path.isfile(os.path.join(proj, "platformio.ini")):
            QMessageBox.information(
                self,
                "No Active Project",
                "Open a file inside a PlatformIO project (containing platformio.ini) or select one from the toolbar.",
            )
            return None
        return proj

    def _pio_step(self, args: List[str], cwd: str, label: str = "PlatformIO") -> TaskStep:
        return TaskStep(
            program=self.tools.pio_cmd[0],
            args=[*self.tools.pio_cmd[1:], *args],
            cwd=cwd,
            label=label,
        )

    def _env_args(self) -> List[str]:
        return ["-e", self._active_env] if self._active_env else []

    def action_build(self) -> None:
        proj = self._require_project()
        if not proj or self.runner.is_running():
            return
        self.editor.save_modified_for_project(proj)
        self.problems_panel.clear()
        self.bottom_tabs.setCurrentWidget(self.output_panel)
        step = self._pio_step(["run", *self._env_args()], proj, "Build")
        self.runner.run_steps(f"Build: {os.path.basename(proj)}", [step], cwd=proj)

    def action_clean(self) -> None:
        proj = self._require_project()
        if not proj or self.runner.is_running():
            return
        self.bottom_tabs.setCurrentWidget(self.output_panel)
        step = self._pio_step(["run", "--target", "clean", *self._env_args()], proj, "Clean")
        self.runner.run_steps(f"Clean: {os.path.basename(proj)}", [step], cwd=proj)

    def action_flash(self) -> None:
        if not self._require_project() or self.runner.is_running():
            return
        self._pending_flash_after_probe = True
        self.check_connection()

    def _execute_flash(self) -> None:
        proj = self._require_project()
        if not proj or self.runner.is_running():
            return
        self.editor.save_modified_for_project(proj)
        self.problems_panel.clear()
        self.bottom_tabs.setCurrentWidget(self.output_panel)

        # Release serial & SDI handles while flashing
        self.serial_panel.suspend_for_flash()
        if self.sdi_panel.is_running():
            self.sdi_panel.stop()

        proto = self.settings.upload_protocol
        env_args = self._env_args()
        env_name = self._active_env
        build_dir = os.path.join(proj, ".pio", "build", env_name) if env_name else ""
        fw_elf = os.path.join(build_dir, "firmware.elf")
        fw_bin = os.path.join(build_dir, "firmware.bin")

        steps: List[TaskStep] = []
        if proto == "wlink" and self.tools.wlink_exe and build_dir:
            steps.append(self._pio_step(["run", *env_args], proj, "Build"))
            steps.append(
                TaskStep(
                    program=self.tools.wlink_exe,
                    args=["flash", fw_elf, "--speed", self.settings.swio_speed],
                    cwd=proj,
                    label="Flash (wlink)",
                )
            )
            label = f"Build & Flash (wlink): {os.path.basename(proj)}"
        elif proto == "minichlink" and self.tools.minichlink_exe and build_dir:
            steps.append(self._pio_step(["run", *env_args], proj, "Build"))
            steps.append(
                TaskStep(
                    program=self.tools.minichlink_exe,
                    args=["-w", fw_bin, "flash", "-b"],
                    cwd=proj,
                    label="Flash (minichlink)",
                    minichlink_watchdog=True,
                )
            )
            label = f"Build & Flash (minichlink): {os.path.basename(proj)}"
        else:
            steps.append(self._pio_step(["run", "--target", "upload", *env_args], proj, "PlatformIO Upload"))
            label = f"Build & Upload (PIO): {os.path.basename(proj)}"

        self.runner.run_steps(label, steps, cwd=proj)

    def action_chip(self, action: str) -> None:
        if self.runner.is_running():
            return
        self.refresh_tools()
        if action == "erase":
            ans = QMessageBox.question(
                self,
                "Erase Flash",
                "Erase the entire CH32V003 flash memory?\nThis stops any running firmware (including buzzer output).",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes,
            )
            if ans != QMessageBox.StandardButton.Yes:
                return
        cwd = self._active_project_dir or os.getcwd()
        if self.tools.wlink_exe:
            step = TaskStep(
                program=self.tools.wlink_exe,
                args=[action],
                cwd=cwd,
                label=f"wlink {action}",
            )
        elif self.tools.minichlink_exe and action in ("erase", "reset", "halt", "resume"):
            mc_flag = {"erase": "-E", "reset": "-b", "halt": "-a", "resume": "-e"}[action]
            step = TaskStep(
                program=self.tools.minichlink_exe,
                args=[mc_flag],
                cwd=cwd,
                label=f"minichlink {action}",
                minichlink_watchdog=True,
            )
        else:
            QMessageBox.warning(
                self,
                "Programmer Tool Missing",
                "Neither wlink nor minichlink was found.\n"
                "Run Build once to download PlatformIO's WCH toolchain (including wlink).",
            )
            return
        self.bottom_tabs.setCurrentWidget(self.output_panel)
        self.runner.run_steps(f"Chip Action: {action.capitalize()}", [step])

    def action_setup_pio(self) -> None:
        if self.runner.is_running():
            return
        self.bottom_tabs.setCurrentWidget(self.output_panel)
        step = TaskStep(
            program=sys.executable,
            args=["-m", "pip", "install", "-U", "platformio"],
            cwd=os.getcwd(),
            label="Setup PlatformIO",
        )
        self.runner.run_steps("Install / Update PlatformIO", [step])

    def _on_task_started(self, label: str) -> None:
        self._set_busy(True)
        self.output_panel.set_status(f"Running: {label}")

    def _on_task_finished(self, success: bool, _code: int, elapsed: float, label: str) -> None:
        self._set_busy(False)
        self.refresh_tools()
        state = "Succeeded" if success else "Failed"
        self.output_panel.set_status(f"{label} — {state} ({elapsed:.2f}s)")
        self.serial_panel.resume_after_flash()
        if not success and self.problems_panel.tree.topLevelItemCount() > 0:
            self.bottom_tabs.setCurrentWidget(self.problems_panel)

    def _set_busy(self, busy: bool) -> None:
        self.btn_build.setEnabled(not busy)
        self.btn_flash.setEnabled(not busy)
        self.btn_clean.setEnabled(not busy)
        self.btn_erase.setEnabled(not busy)
        self.btn_reset.setEnabled(not busy)
        self.btn_stop.setEnabled(busy)
        self.btn_stop.setIcon(self._icons["stop"] if busy else self._icons["stop_muted"])
        self.hardware_panel.set_busy(busy)

    def _on_task_log(self, text: str, level: str) -> None:
        self.output_panel.append_line(text, level)

    def _on_diagnostic(self, abs_file: str, line: int, col: int, sev: str, msg: str) -> None:
        self.problems_panel.add_diagnostic(abs_file, line, col, sev, msg)

    def _on_memory_usage(
        self,
        ram_pct: float,
        ram_used: int,
        ram_total: int,
        flash_pct: float,
        flash_used: int,
        flash_total: int,
    ) -> None:
        self.hardware_panel.update_memory(ram_pct, ram_used, ram_total, flash_pct, flash_used, flash_total)
        self.sb_memory.setText(f"RAM: {ram_pct:.1f}%  |  Flash: {flash_pct:.1f}%")

    # ---------------- Help Dialogs ----------------
    def _show_wiring_dialog(self) -> None:
        QMessageBox.information(
            self,
            "RVPC Wiring Guide",
            "<h3>Olimex RVPC ↔ WCH-LinkE Connections</h3>"
            "<ul>"
            "<li><b>WCH-LinkE SWDIO</b> → <b>RVPC PGM (PD1)</b></li>"
            "<li><b>WCH-LinkE GND</b> → <b>RVPC GND</b></li>"
            "<li><b>Power</b>: Use a 5V DC barrel adapter <i>OR</i> WCH-LinkE 5V pin (not both simultaneously).</li>"
            "<li><b>Mode</b>: WCH-LinkE must be in <b>RISC-V mode (1A86:8010)</b>.</li>"
            "<li><b>Windows driver</b>: Bind <b>WinUSB</b> on Interface 0 using Zadig.</li>"
            "<li><b>Linux permissions</b>: Run <code>./GUI-IDE/setup-linux.sh</code> to install udev rules "
            "(<code>99-wch-link.rules</code>).</li>"
            "<li><b>Important</b>: Unplug any PS/2 keyboard while flashing (PD1 is shared).</li>"
            "</ul>",
        )

    def _show_about_dialog(self) -> None:
        QMessageBox.about(
            self,
            f"About {APP_NAME}",
            f"<h3>{APP_NAME} v{APP_VERSION}</h3>"
            "<p>Lightweight, modern PySide6 development environment for the "
            "<b>Olimex RVPC (CH32V003)</b> retro-computer.</p>"
            "<p>Integrates PlatformIO Core, <code>wlink</code>, and <code>minichlink</code> "
            "with fast editing, hardware diagnostics, RAM/Flash telemetry, "
            "UART Serial Monitor, and SDI debug streaming.</p>",
        )

    # ---------------- Shutdown ----------------
    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        if not self.editor.confirm_close_all():
            event.ignore()
            return

        self.rain_engine.set_enabled(False)
        if self.runner.is_running():
            self.runner.stop()
        self.serial_panel.shutdown()
        self.sdi_panel.shutdown()

        # Persist settings
        self.settings.open_projects = self.explorer.projects()
        self.settings.serial_baud = self.serial_panel.current_baud()
        self.settings.window_maximized = self.isMaximized()
        if not self.isMaximized():
            geo = self.geometry()
            self.settings.window_width = geo.width()
            self.settings.window_height = geo.height()
            self.settings.window_x = geo.x()
            self.settings.window_y = geo.y()
        self.settings.h_splitter_sizes = self.h_splitter.sizes()
        self.settings.v_splitter_sizes = self.v_splitter.sizes()
        save_settings(self.settings)
        event.accept()


def main() -> int:
    app = QApplication(sys.argv)
    app.setOrganizationName(APP_ORG)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    win = MainWindow()
    win.show()
    return app.exec()

"""Lazy-loaded multi-project Explorer tree with per-project roots, open-file markers, and close actions."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QAction, QFont, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .tools import discover_projects

_HIDDEN_NAMES = {".git", ".pio", "__pycache__", ".vscode", ".pytest_cache"}
_ROLE_PATH = Qt.ItemDataRole.UserRole
_ROLE_KIND = Qt.ItemDataRole.UserRole + 1  # "project" | "dir" | "file" | "dummy"
_ROLE_LOADED = Qt.ItemDataRole.UserRole + 2


class WorkspaceExplorer(QWidget):
    fileActivated = Signal(str)
    closeFileRequested = Signal(str)
    closeFilesUnderRequested = Signal(str)
    closeProjectRequested = Signal(str)
    openWorkspaceRequested = Signal()
    addProjectRequested = Signal()
    newProjectRequested = Signal()
    projectSelected = Signal(str)
    fileRenamed = Signal(str, str)
    pathDeleted = Signal(str)
    projectsChanged = Signal(list)

    def __init__(self, icons: Dict[str, QIcon], parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._icons = icons
        self._projects: List[str] = []
        self._active_project = ""
        self._workspace_dir = ""
        self._show_hidden = False
        self._open_files_nc: Set[str] = set()
        self._filter_text = ""

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        # Header row
        header_widget = QWidget()
        header_widget.setObjectName("explorerHeader")
        header = QHBoxLayout(header_widget)
        header.setContentsMargins(8, 6, 6, 2)
        header.setSpacing(2)
        self.lbl_title = QLabel("PROJECTS")
        self.lbl_title.setStyleSheet("font-weight: 600; font-size: 8.5pt; letter-spacing: 0.6px;")
        header.addWidget(self.lbl_title, 1)

        self.btn_open = self._mk_btn("folder", "Open / Add Project Folder")
        self.btn_new_proj = self._mk_btn("new_project", "New RVPC Project")
        self.btn_new_file = self._mk_btn("new_file", "New File")
        self.btn_new_folder = self._mk_btn("new_folder", "New Folder")
        self.btn_close_proj = self._mk_btn("close_project", "Close Selected Project")
        self.btn_refresh = self._mk_btn("refresh", "Refresh Explorer")
        for b in (
            self.btn_open,
            self.btn_new_proj,
            self.btn_new_file,
            self.btn_new_folder,
            self.btn_close_proj,
            self.btn_refresh,
        ):
            header.addWidget(b)
        layout.addWidget(header_widget)

        # Filter input
        filter_wrap = QHBoxLayout()
        filter_wrap.setContentsMargins(6, 0, 6, 2)
        self.filter_input = QLineEdit()
        self.filter_input.setPlaceholderText("Filter files...")
        self.filter_input.setClearButtonEnabled(True)
        self.filter_input.textChanged.connect(self._on_filter_changed)
        filter_wrap.addWidget(self.filter_input)
        layout.addLayout(filter_wrap)

        # Lazy multi-project QTreeWidget
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setColumnCount(1)
        self.tree.setAnimated(False)
        self.tree.setIndentation(16)
        self.tree.setUniformRowHeights(True)
        self.tree.setIconSize(QSize(15, 15))
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._show_context_menu)
        self.tree.itemExpanded.connect(self._on_item_expanded)
        self.tree.itemDoubleClicked.connect(self._on_item_double_clicked)
        layout.addWidget(self.tree, 1)

        # Button signals
        self.btn_open.clicked.connect(self.addProjectRequested.emit)
        self.btn_new_proj.clicked.connect(self.newProjectRequested.emit)
        self.btn_new_file.clicked.connect(lambda: self._create_file(self._selected_dir()))
        self.btn_new_folder.clicked.connect(lambda: self._create_folder(self._selected_dir()))
        self.btn_close_proj.clicked.connect(self._close_selected_project)
        self.btn_refresh.clicked.connect(self.refresh)

    def _mk_btn(self, icon_name: str, tooltip: str) -> QToolButton:
        b = QToolButton()
        b.setIcon(self._icons[icon_name])
        b.setIconSize(QSize(15, 15))
        b.setToolTip(tooltip)
        b.setFixedSize(24, 24)
        return b

    def update_icons(self, icons: Dict[str, QIcon]) -> None:
        self._icons = icons
        self.btn_open.setIcon(icons["folder"])
        self.btn_new_proj.setIcon(icons["new_project"])
        self.btn_new_file.setIcon(icons["new_file"])
        self.btn_new_folder.setIcon(icons["new_folder"])
        self.btn_close_proj.setIcon(icons["close_project"])
        self.btn_refresh.setIcon(icons["refresh"])
        self._refresh_item_decorations()

    # ---------------- Project list API ----------------
    def workspace_dir(self) -> str:
        return self._workspace_dir or (self._projects[0] if self._projects else "")

    def projects(self) -> List[str]:
        return list(self._projects)

    def set_workspace(self, path: str) -> None:
        """Open a workspace folder: isolates each PlatformIO project as its own root node."""
        if not path or not os.path.isdir(path):
            return
        norm = os.path.normpath(os.path.abspath(path))
        self._workspace_dir = norm
        self.clear_projects(emit_signal=False)

        if os.path.isfile(os.path.join(norm, "platformio.ini")):
            self.add_project(norm, expand=True, emit_signal=False)
        else:
            found = discover_projects(norm, max_depth=3)
            if found:
                for i, proj in enumerate(found):
                    self.add_project(proj, expand=(i == 0), emit_signal=False)
            else:
                self.add_project(norm, expand=True, emit_signal=False)
        self.projectsChanged.emit(self.projects())

    def set_projects(self, project_paths: List[str]) -> None:
        self.clear_projects(emit_signal=False)
        for i, p in enumerate(project_paths):
            if os.path.isdir(p):
                self.add_project(p, expand=(i == 0), emit_signal=False)
        if self._projects and not self._workspace_dir:
            self._workspace_dir = os.path.dirname(self._projects[0])
        self.projectsChanged.emit(self.projects())

    def add_project(self, path: str, expand: bool = True, emit_signal: bool = True) -> None:
        if not path or not os.path.isdir(path):
            return
        norm = os.path.normpath(os.path.abspath(path))
        nc = os.path.normcase(norm)
        for existing in self._projects:
            if os.path.normcase(existing) == nc:
                # Focus existing node
                item = self._find_top_item(norm)
                if item:
                    self.tree.setCurrentItem(item)
                    if expand:
                        item.setExpanded(True)
                return

        self._projects.append(norm)
        if not self._workspace_dir:
            self._workspace_dir = os.path.dirname(norm)

        item = self._make_project_item(norm)
        self.tree.addTopLevelItem(item)
        if expand:
            item.setExpanded(True)
        self.tree.setCurrentItem(item)
        self._update_header_title()
        if emit_signal:
            self.projectsChanged.emit(self.projects())

    def remove_project(self, path: str, emit_signal: bool = True) -> None:
        if not path:
            return
        nc = os.path.normcase(os.path.normpath(os.path.abspath(path)))
        self._projects = [p for p in self._projects if os.path.normcase(p) != nc]
        for i in range(self.tree.topLevelItemCount()):
            it = self.tree.topLevelItem(i)
            if it and os.path.normcase(it.data(0, _ROLE_PATH) or "") == nc:
                self.tree.takeTopLevelItem(i)
                break
        if os.path.normcase(self._active_project) == nc:
            self._active_project = ""
        self._update_header_title()
        if emit_signal:
            self.projectsChanged.emit(self.projects())

    def clear_projects(self, emit_signal: bool = True) -> None:
        self._projects.clear()
        self._active_project = ""
        self.tree.clear()
        self._update_header_title()
        if emit_signal:
            self.projectsChanged.emit(self.projects())

    def set_active_project(self, path: str) -> None:
        self._active_project = os.path.normpath(os.path.abspath(path)) if path else ""
        self._refresh_item_decorations()

    def set_open_files(self, normcase_paths: Set[str]) -> None:
        self._open_files_nc = set(normcase_paths)
        self._refresh_item_decorations()

    def set_show_hidden(self, show: bool) -> None:
        self._show_hidden = show
        self.refresh()

    def refresh(self) -> None:
        expanded_paths: Set[str] = set()
        self._collect_expanded(self.tree.invisibleRootItem(), expanded_paths)
        cur_projects = list(self._projects)
        self.tree.clear()
        self._projects.clear()
        for p in cur_projects:
            if os.path.isdir(p):
                self._projects.append(p)
                item = self._make_project_item(p)
                self.tree.addTopLevelItem(item)
                if os.path.normcase(p) in expanded_paths:
                    self._ensure_loaded(item)
                    item.setExpanded(True)
                    self._restore_expanded(item, expanded_paths)
        self._update_header_title()
        if self._filter_text:
            self._apply_filter()

    def _update_header_title(self) -> None:
        count = len(self._projects)
        self.lbl_title.setText(f"PROJECTS ({count})" if count else "PROJECTS")

    # ---------------- Tree construction (lazy) ----------------
    def _make_project_item(self, path: str) -> QTreeWidgetItem:
        item = QTreeWidgetItem([os.path.basename(path) or path])
        item.setData(0, _ROLE_PATH, path)
        item.setData(0, _ROLE_KIND, "project")
        item.setData(0, _ROLE_LOADED, False)
        item.setToolTip(0, path)
        self._style_project_item(item)
        item.addChild(self._make_dummy())
        return item

    def _make_dummy(self) -> QTreeWidgetItem:
        d = QTreeWidgetItem(["Loading..."])
        d.setData(0, _ROLE_KIND, "dummy")
        return d

    def _style_project_item(self, item: QTreeWidgetItem) -> None:
        path = item.data(0, _ROLE_PATH) or ""
        is_active = bool(self._active_project) and os.path.normcase(path) == os.path.normcase(self._active_project)
        name = os.path.basename(path) or path
        item.setText(0, f"{name}" if not is_active else f"{name}  ★")
        f = QFont(item.font(0))
        f.setBold(True)
        item.setFont(0, f)
        ic_key = "project_active" if is_active else "project"
        if ic_key in self._icons:
            item.setIcon(0, self._icons[ic_key])

    def _ensure_loaded(self, item: QTreeWidgetItem) -> None:
        if item.data(0, _ROLE_LOADED):
            return
        kind = item.data(0, _ROLE_KIND)
        if kind not in ("project", "dir"):
            return
        path = item.data(0, _ROLE_PATH)
        if not path or not os.path.isdir(path):
            return

        item.takeChildren()
        try:
            entries = list(os.scandir(path))
        except OSError:
            item.setData(0, _ROLE_LOADED, True)
            return

        dirs = []
        files = []
        for entry in entries:
            name = entry.name
            if not self._show_hidden and (name in _HIDDEN_NAMES or name.startswith(".")):
                continue
            try:
                if entry.is_dir():
                    dirs.append(entry)
                else:
                    files.append(entry)
            except OSError:
                continue

        dirs.sort(key=lambda e: e.name.lower())
        files.sort(key=lambda e: e.name.lower())

        for d in dirs:
            fp = os.path.normpath(d.path)
            is_nested_proj = os.path.isfile(os.path.join(fp, "platformio.ini"))
            child = QTreeWidgetItem([d.name])
            child.setData(0, _ROLE_PATH, fp)
            child.setData(0, _ROLE_KIND, "dir")
            child.setData(0, _ROLE_LOADED, False)
            child.setToolTip(0, f"{fp} (Nested PlatformIO project)" if is_nested_proj else fp)
            ic_key = "project" if is_nested_proj else "folder"
            if ic_key in self._icons:
                child.setIcon(0, self._icons[ic_key])
            child.addChild(self._make_dummy())
            item.addChild(child)

        for f in files:
            fp = os.path.normpath(f.path)
            child = QTreeWidgetItem([f.name])
            child.setData(0, _ROLE_PATH, fp)
            child.setData(0, _ROLE_KIND, "file")
            child.setData(0, _ROLE_LOADED, True)
            child.setToolTip(0, fp)
            self._style_file_item(child)
            item.addChild(child)

        item.setData(0, _ROLE_LOADED, True)

    def _style_file_item(self, item: QTreeWidgetItem) -> None:
        fp = item.data(0, _ROLE_PATH) or ""
        is_open = os.path.normcase(fp) in self._open_files_nc
        base = os.path.basename(fp)
        item.setText(0, f"● {base}" if is_open else base)
        f = QFont(item.font(0))
        f.setBold(is_open)
        item.setFont(0, f)
        if "file" in self._icons:
            item.setIcon(0, self._icons["file"])

    def _refresh_item_decorations(self, parent: Optional[QTreeWidgetItem] = None) -> None:
        root = parent or self.tree.invisibleRootItem()
        for i in range(root.childCount()):
            ch = root.child(i)
            kind = ch.data(0, _ROLE_KIND)
            if kind == "project":
                self._style_project_item(ch)
                self._refresh_item_decorations(ch)
            elif kind == "dir":
                fp = ch.data(0, _ROLE_PATH) or ""
                is_nested = os.path.isfile(os.path.join(fp, "platformio.ini"))
                ic_key = "project" if is_nested else "folder"
                if ic_key in self._icons:
                    ch.setIcon(0, self._icons[ic_key])
                if ch.data(0, _ROLE_LOADED):
                    self._refresh_item_decorations(ch)
            elif kind == "file":
                self._style_file_item(ch)

    def _collect_expanded(self, parent: QTreeWidgetItem, out: Set[str]) -> None:
        for i in range(parent.childCount()):
            ch = parent.child(i)
            if ch.isExpanded():
                fp = ch.data(0, _ROLE_PATH)
                if fp:
                    out.add(os.path.normcase(fp))
                self._collect_expanded(ch, out)

    def _restore_expanded(self, parent: QTreeWidgetItem, expanded: Set[str]) -> None:
        for i in range(parent.childCount()):
            ch = parent.child(i)
            fp = ch.data(0, _ROLE_PATH)
            if fp and os.path.normcase(fp) in expanded and ch.data(0, _ROLE_KIND) == "dir":
                self._ensure_loaded(ch)
                ch.setExpanded(True)
                self._restore_expanded(ch, expanded)

    def _find_top_item(self, path: str) -> Optional[QTreeWidgetItem]:
        nc = os.path.normcase(os.path.normpath(os.path.abspath(path)))
        for i in range(self.tree.topLevelItemCount()):
            it = self.tree.topLevelItem(i)
            if it and os.path.normcase(it.data(0, _ROLE_PATH) or "") == nc:
                return it
        return None

    # ---------------- Filtering ----------------
    def _on_filter_changed(self, text: str) -> None:
        self._filter_text = text.strip().lower()
        self._apply_filter()

    def _apply_filter(self) -> None:
        for i in range(self.tree.topLevelItemCount()):
            proj = self.tree.topLevelItem(i)
            if not self._filter_text:
                self._set_all_visible(proj)
            else:
                self._ensure_loaded(proj)
                matched = self._filter_node(proj, self._filter_text)
                proj.setHidden(not matched)

    def _set_all_visible(self, item: QTreeWidgetItem) -> None:
        item.setHidden(False)
        for i in range(item.childCount()):
            self._set_all_visible(item.child(i))

    def _filter_node(self, item: QTreeWidgetItem, needle: str) -> bool:
        kind = item.data(0, _ROLE_KIND)
        if kind == "dummy":
            return False
        name = (os.path.basename(item.data(0, _ROLE_PATH) or "")).lower()
        if kind == "file":
            hit = needle in name
            item.setHidden(not hit)
            return hit
        # Directory / Project
        any_child_hit = False
        if item.data(0, _ROLE_LOADED):
            for i in range(item.childCount()):
                if self._filter_node(item.child(i), needle):
                    any_child_hit = True
        self_hit = needle in name
        visible = self_hit or any_child_hit
        item.setHidden(not visible)
        if any_child_hit:
            item.setExpanded(True)
        return visible

    # ---------------- Selection & Interactions ----------------
    def _on_item_expanded(self, item: QTreeWidgetItem) -> None:
        self._ensure_loaded(item)

    def _on_item_double_clicked(self, item: QTreeWidgetItem, _col: int) -> None:
        if item.data(0, _ROLE_KIND) == "file":
            path = item.data(0, _ROLE_PATH)
            if path and os.path.isfile(path):
                self.fileActivated.emit(path)

    def _selected_item(self) -> Optional[QTreeWidgetItem]:
        return self.tree.currentItem()

    def _selected_project_path(self) -> str:
        it = self._selected_item()
        while it is not None:
            if it.data(0, _ROLE_KIND) == "project":
                return it.data(0, _ROLE_PATH) or ""
            it = it.parent()
        return self._active_project or (self._projects[0] if self._projects else "")

    def _selected_dir(self) -> str:
        it = self._selected_item()
        if not it:
            return self._selected_project_path()
        fp = it.data(0, _ROLE_PATH) or ""
        return fp if os.path.isdir(fp) else os.path.dirname(fp)

    def _close_selected_project(self) -> None:
        proj = self._selected_project_path()
        if proj:
            self.closeProjectRequested.emit(proj)

    def _has_open_files_under(self, folder_path: str) -> bool:
        prefix = os.path.normcase(os.path.normpath(os.path.abspath(folder_path)))
        return any(p == prefix or p.startswith(prefix + os.sep) for p in self._open_files_nc)

    # ---------------- File CRUD ----------------
    def _create_file(self, parent_dir: str) -> None:
        if not parent_dir or not os.path.isdir(parent_dir):
            return
        name, ok = QInputDialog.getText(self, "New File", f"File name in {os.path.basename(parent_dir)}:")
        if not ok or not name.strip():
            return
        target = os.path.join(parent_dir, name.strip())
        if os.path.exists(target):
            QMessageBox.warning(self, "Exists", f"Already exists:\n{target}")
            return
        try:
            Path(target).parent.mkdir(parents=True, exist_ok=True)
            Path(target).write_text("", encoding="utf-8")
            self.refresh()
            self.fileActivated.emit(target)
        except Exception as exc:
            QMessageBox.critical(self, "Error", f"Could not create file:\n{exc}")

    def _create_folder(self, parent_dir: str) -> None:
        if not parent_dir or not os.path.isdir(parent_dir):
            return
        name, ok = QInputDialog.getText(self, "New Folder", f"Folder name in {os.path.basename(parent_dir)}:")
        if not ok or not name.strip():
            return
        target = os.path.join(parent_dir, name.strip())
        try:
            Path(target).mkdir(parents=True, exist_ok=False)
            self.refresh()
        except Exception as exc:
            QMessageBox.critical(self, "Error", f"Could not create folder:\n{exc}")

    def _rename_path(self, path: str) -> None:
        if not path:
            return
        old_name = os.path.basename(path)
        new_name, ok = QInputDialog.getText(self, "Rename", "New name:", text=old_name)
        if not ok or not new_name.strip() or new_name.strip() == old_name:
            return
        new_path = os.path.join(os.path.dirname(path), new_name.strip())
        if os.path.exists(new_path):
            QMessageBox.warning(self, "Exists", f"Already exists:\n{new_path}")
            return
        try:
            os.rename(path, new_path)
            self.fileRenamed.emit(path, new_path)
            self.refresh()
        except Exception as exc:
            QMessageBox.critical(self, "Error", f"Rename failed:\n{exc}")

    def _delete_path(self, path: str) -> None:
        if not path:
            return
        name = os.path.basename(path)
        kind = "folder" if os.path.isdir(path) else "file"
        res = QMessageBox.warning(
            self,
            "Delete",
            f"Permanently delete {kind} '{name}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if res != QMessageBox.StandardButton.Yes:
            return
        try:
            if os.path.isdir(path):
                shutil.rmtree(path)
            else:
                os.remove(path)
            self.pathDeleted.emit(path)
            self.refresh()
        except Exception as exc:
            QMessageBox.critical(self, "Error", f"Delete failed:\n{exc}")

    def _reveal_in_os(self, path: str) -> None:
        if not path:
            return
        try:
            if os.name == "nt":
                if os.path.isfile(path):
                    subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
                else:
                    subprocess.Popen(["explorer", os.path.normpath(path)])
            elif sys.platform == "darwin":
                if os.path.isfile(path):
                    subprocess.Popen(["open", "-R", path])
                else:
                    subprocess.Popen(["open", path])
            else:
                folder = os.path.dirname(path) if os.path.isfile(path) else path
                subprocess.Popen(["xdg-open", folder], start_new_session=True)
        except Exception as exc:
            QMessageBox.warning(self, "Reveal Failed", f"Could not open file manager:\n{exc}")

    # ---------------- Context Menu ----------------
    def _show_context_menu(self, pos) -> None:
        item = self.tree.itemAt(pos)
        menu = QMenu(self)

        if item is None:
            act_add = QAction("Add Project / Folder...", self)
            act_add.triggered.connect(self.addProjectRequested.emit)
            menu.addAction(act_add)
            act_np = QAction("New RVPC Project...", self)
            act_np.triggered.connect(self.newProjectRequested.emit)
            menu.addAction(act_np)
            act_ws = QAction("Open Workspace...", self)
            act_ws.triggered.connect(self.openWorkspaceRequested.emit)
            menu.addAction(act_ws)
            act_ref = QAction("Refresh", self)
            act_ref.triggered.connect(self.refresh)
            menu.addAction(act_ref)
            menu.exec(self.tree.viewport().mapToGlobal(pos))
            return

        kind = item.data(0, _ROLE_KIND)
        path = item.data(0, _ROLE_PATH) or ""

        if kind == "project":
            if os.path.isfile(os.path.join(path, "platformio.ini")):
                act_active = QAction("Set as Active Project", self)
                act_active.triggered.connect(lambda: self.projectSelected.emit(path))
                menu.addAction(act_active)

            act_close_proj = QAction("Close Project", self)
            act_close_proj.triggered.connect(lambda: self.closeProjectRequested.emit(path))
            menu.addAction(act_close_proj)

            act_close_files = QAction("Close Open Files in Project", self)
            act_close_files.setEnabled(self._has_open_files_under(path))
            act_close_files.triggered.connect(lambda: self.closeFilesUnderRequested.emit(path))
            menu.addAction(act_close_files)

            menu.addSeparator()
            act_nf = QAction("New File...", self)
            act_nf.triggered.connect(lambda: self._create_file(path))
            menu.addAction(act_nf)
            act_nd = QAction("New Folder...", self)
            act_nd.triggered.connect(lambda: self._create_folder(path))
            menu.addAction(act_nd)
            menu.addSeparator()
            act_copy = QAction("Copy Path", self)
            act_copy.triggered.connect(lambda: QApplication.clipboard().setText(path))
            menu.addAction(act_copy)
            act_rev = QAction("Reveal in File Explorer", self)
            act_rev.triggered.connect(lambda: self._reveal_in_os(path))
            menu.addAction(act_rev)
            act_ref = QAction("Refresh", self)
            act_ref.triggered.connect(self.refresh)
            menu.addAction(act_ref)

        elif kind == "dir":
            if os.path.isfile(os.path.join(path, "platformio.ini")):
                act_prom = QAction("Open as Separate Project", self)
                act_prom.triggered.connect(lambda: self.add_project(path, expand=True))
                menu.addAction(act_prom)
                act_active = QAction("Set as Active Project", self)
                act_active.triggered.connect(lambda: self.projectSelected.emit(path))
                menu.addAction(act_active)
                menu.addSeparator()

            act_nf = QAction("New File...", self)
            act_nf.triggered.connect(lambda: self._create_file(path))
            menu.addAction(act_nf)
            act_nd = QAction("New Folder...", self)
            act_nd.triggered.connect(lambda: self._create_folder(path))
            menu.addAction(act_nd)

            if self._has_open_files_under(path):
                act_cf = QAction("Close Open Files in Folder", self)
                act_cf.triggered.connect(lambda: self.closeFilesUnderRequested.emit(path))
                menu.addAction(act_cf)

            menu.addSeparator()
            act_ren = QAction("Rename...", self)
            act_ren.triggered.connect(lambda: self._rename_path(path))
            menu.addAction(act_ren)
            act_del = QAction("Delete...", self)
            act_del.triggered.connect(lambda: self._delete_path(path))
            menu.addAction(act_del)
            menu.addSeparator()
            act_copy = QAction("Copy Path", self)
            act_copy.triggered.connect(lambda: QApplication.clipboard().setText(path))
            menu.addAction(act_copy)
            act_rev = QAction("Reveal in File Explorer", self)
            act_rev.triggered.connect(lambda: self._reveal_in_os(path))
            menu.addAction(act_rev)

        elif kind == "file":
            is_open = os.path.normcase(path) in self._open_files_nc
            act_open = QAction("Open", self)
            act_open.triggered.connect(lambda: self.fileActivated.emit(path))
            menu.addAction(act_open)

            act_close = QAction("Close File", self)
            act_close.setEnabled(is_open)
            act_close.triggered.connect(lambda: self.closeFileRequested.emit(path))
            menu.addAction(act_close)

            menu.addSeparator()
            act_ren = QAction("Rename...", self)
            act_ren.triggered.connect(lambda: self._rename_path(path))
            menu.addAction(act_ren)
            act_del = QAction("Delete...", self)
            act_del.triggered.connect(lambda: self._delete_path(path))
            menu.addAction(act_del)
            menu.addSeparator()
            act_copy = QAction("Copy Path", self)
            act_copy.triggered.connect(lambda: QApplication.clipboard().setText(path))
            menu.addAction(act_copy)
            act_rev = QAction("Reveal in File Explorer", self)
            act_rev.triggered.connect(lambda: self._reveal_in_os(path))
            menu.addAction(act_rev)

        menu.exec(self.tree.viewport().mapToGlobal(pos))

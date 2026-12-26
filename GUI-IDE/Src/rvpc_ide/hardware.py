"""WCH-LinkE & CH32V003 hardware control sidebar card, diagnostics, and RAM/Flash gauges."""

from __future__ import annotations

from typing import Dict, Optional

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .theme import ThemePalette
from .tools import HardwareStatus


class HardwarePanel(QWidget):
    checkRequested = Signal()
    switchModeRequested = Signal()
    chipActionRequested = Signal(str)  # "erase", "reset", "halt", "resume", "unprotect"
    protocolChanged = Signal(str)      # "wlink", "minichlink", "pio"
    speedChanged = Signal(str)         # "high", "medium", "low"

    def __init__(
        self,
        palette: ThemePalette,
        icons: Dict[str, QIcon],
        initial_protocol: str = "wlink",
        initial_speed: str = "high",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._palette = palette
        self._icons = icons
        self._last_status = HardwareStatus()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        outer.addWidget(scroll)

        body = QWidget()
        body.setObjectName("hardwareBody")
        body.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        layout = QVBoxLayout(body)
        layout.setContentsMargins(8, 8, 8, 10)
        layout.setSpacing(8)
        scroll.setWidget(body)

        # --- Card 1: Connection Status ---
        status_card = QFrame()
        status_card.setObjectName("card")
        sc_layout = QVBoxLayout(status_card)
        sc_layout.setContentsMargins(10, 9, 10, 10)
        sc_layout.setSpacing(6)

        lbl_hdr = QLabel("WCH-LINKE & TARGET")
        lbl_hdr.setObjectName("cardTitle")
        sc_layout.addWidget(lbl_hdr)

        self.badge = QLabel("● Unknown")
        self.badge.setWordWrap(True)
        self.badge.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        sc_layout.addWidget(self.badge)

        info_grid = QGridLayout()
        info_grid.setContentsMargins(0, 2, 0, 2)
        info_grid.setHorizontalSpacing(8)
        info_grid.setVerticalSpacing(3)
        info_grid.setColumnStretch(0, 0)
        info_grid.setColumnStretch(1, 1)

        self.val_probe = self._mk_val()
        self.val_chip = self._mk_val()
        self.val_chipid = self._mk_val()
        self.val_flash = self._mk_val()
        self.val_uid = self._mk_val()
        self.val_prot = self._mk_val()
        self.val_isa = self._mk_val()
        self.val_com = self._mk_val()

        rows = [
            ("Probe", self.val_probe),
            ("Chip", self.val_chip),
            ("Chip ID", self.val_chipid),
            ("Flash", self.val_flash),
            ("UID", self.val_uid),
            ("Protection", self.val_prot),
            ("ISA", self.val_isa),
            ("UART Port", self.val_com),
        ]
        for r, (label, val_widget) in enumerate(rows):
            k = QLabel(label)
            k.setObjectName("hwKey")
            k.setMinimumWidth(64)
            k.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
            info_grid.addWidget(k, r, 0)
            info_grid.addWidget(val_widget, r, 1)
        sc_layout.addLayout(info_grid)

        self.diag_label = QLabel("")
        self.diag_label.setWordWrap(True)
        self.diag_label.setVisible(False)
        sc_layout.addWidget(self.diag_label)

        self.btn_switch_rv = QPushButton("Switch ARM → RISC-V")
        self.btn_switch_rv.setObjectName("warningBtn")
        self.btn_switch_rv.setFixedHeight(28)
        self.btn_switch_rv.setVisible(False)
        self.btn_switch_rv.clicked.connect(self.switchModeRequested.emit)
        sc_layout.addWidget(self.btn_switch_rv)

        self.btn_check = QPushButton("Check Connection")
        self.btn_check.setObjectName("primaryBtn")
        self.btn_check.setFixedHeight(28)
        self.btn_check.setIcon(icons["link_white"])
        self.btn_check.setIconSize(QSize(14, 14))
        self.btn_check.clicked.connect(self.checkRequested.emit)
        sc_layout.addWidget(self.btn_check)

        layout.addWidget(status_card)

        # --- Card 2: Chip Controls ---
        ctrl_card = QFrame()
        ctrl_card.setObjectName("card")
        cc_layout = QVBoxLayout(ctrl_card)
        cc_layout.setContentsMargins(10, 9, 10, 10)
        cc_layout.setSpacing(6)

        lbl_ctrl = QLabel("CHIP ACTIONS")
        lbl_ctrl.setObjectName("cardTitle")
        cc_layout.addWidget(lbl_ctrl)

        grid = QGridLayout()
        grid.setSpacing(6)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)

        self.btn_erase = QPushButton("Erase")
        self.btn_erase.setObjectName("dangerBtn")
        self.btn_erase.setIcon(icons["erase"])
        self.btn_reset = QPushButton("Reset")
        self.btn_reset.setIcon(icons["reset"])
        self.btn_halt = QPushButton("Halt")
        self.btn_halt.setIcon(icons["halt"])
        self.btn_resume = QPushButton("Resume")
        self.btn_resume.setIcon(icons["build"])
        self.btn_unprotect = QPushButton("Unprotect Flash")

        for b in (self.btn_erase, self.btn_reset, self.btn_halt, self.btn_resume, self.btn_unprotect):
            b.setFixedHeight(28)
            b.setIconSize(QSize(13, 13))
            b.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        grid.addWidget(self.btn_erase, 0, 0)
        grid.addWidget(self.btn_reset, 0, 1)
        grid.addWidget(self.btn_halt, 1, 0)
        grid.addWidget(self.btn_resume, 1, 1)
        grid.addWidget(self.btn_unprotect, 2, 0, 1, 2)
        cc_layout.addLayout(grid)

        self.btn_erase.clicked.connect(lambda: self.chipActionRequested.emit("erase"))
        self.btn_reset.clicked.connect(lambda: self.chipActionRequested.emit("reset"))
        self.btn_halt.clicked.connect(lambda: self.chipActionRequested.emit("halt"))
        self.btn_resume.clicked.connect(lambda: self.chipActionRequested.emit("resume"))
        self.btn_unprotect.clicked.connect(lambda: self.chipActionRequested.emit("unprotect"))

        layout.addWidget(ctrl_card)

        # --- Card 3: Upload Settings ---
        cfg_card = QFrame()
        cfg_card.setObjectName("card")
        cf_layout = QVBoxLayout(cfg_card)
        cf_layout.setContentsMargins(10, 9, 10, 10)
        cf_layout.setSpacing(6)

        lbl_cfg = QLabel("UPLOAD SETTINGS")
        lbl_cfg.setObjectName("cardTitle")
        cf_layout.addWidget(lbl_cfg)

        cfg_grid = QGridLayout()
        cfg_grid.setHorizontalSpacing(8)
        cfg_grid.setVerticalSpacing(6)
        cfg_grid.setColumnStretch(0, 0)
        cfg_grid.setColumnStretch(1, 1)

        self.proto_combo = QComboBox()
        self.proto_combo.addItem("wlink (Recommended)", "wlink")
        self.proto_combo.addItem("minichlink", "minichlink")
        self.proto_combo.addItem("PlatformIO Default", "pio")
        self.proto_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.proto_combo.setMinimumContentsLength(8)
        self.proto_combo.setFixedHeight(28)
        self.proto_combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._set_combo_data(self.proto_combo, initial_protocol)
        self.proto_combo.currentIndexChanged.connect(
            lambda: self.protocolChanged.emit(self.proto_combo.currentData())
        )

        self.speed_combo = QComboBox()
        self.speed_combo.addItem("High (6 MHz)", "high")
        self.speed_combo.addItem("Medium (4 MHz)", "medium")
        self.speed_combo.addItem("Low (400 kHz)", "low")
        self.speed_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.speed_combo.setMinimumContentsLength(8)
        self.speed_combo.setFixedHeight(28)
        self.speed_combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._set_combo_data(self.speed_combo, initial_speed)
        self.speed_combo.currentIndexChanged.connect(
            lambda: self.speedChanged.emit(self.speed_combo.currentData())
        )

        k_proto = QLabel("Protocol")
        k_proto.setObjectName("hwKey")
        k_speed = QLabel("Speed")
        k_speed.setObjectName("hwKey")
        cfg_grid.addWidget(k_proto, 0, 0)
        cfg_grid.addWidget(self.proto_combo, 0, 1)
        cfg_grid.addWidget(k_speed, 1, 0)
        cfg_grid.addWidget(self.speed_combo, 1, 1)
        cf_layout.addLayout(cfg_grid)

        layout.addWidget(cfg_card)

        # --- Card 4: Memory Usage ---
        mem_card = QFrame()
        mem_card.setObjectName("card")
        m_layout = QVBoxLayout(mem_card)
        m_layout.setContentsMargins(10, 9, 10, 10)
        m_layout.setSpacing(5)

        lbl_mem = QLabel("MEMORY USAGE")
        lbl_mem.setObjectName("cardTitle")
        m_layout.addWidget(lbl_mem)

        self.lbl_ram = QLabel("RAM: — / 2048 B")
        self.lbl_ram.setObjectName("hwVal")
        self.bar_ram = QProgressBar()
        self.bar_ram.setRange(0, 100)
        self.bar_ram.setValue(0)
        self.bar_ram.setFormat("—")

        self.lbl_flash = QLabel("Flash: — / 16384 B")
        self.lbl_flash.setObjectName("hwVal")
        self.bar_flash = QProgressBar()
        self.bar_flash.setRange(0, 100)
        self.bar_flash.setValue(0)
        self.bar_flash.setFormat("—")

        m_layout.addWidget(self.lbl_ram)
        m_layout.addWidget(self.bar_ram)
        m_layout.addSpacing(3)
        m_layout.addWidget(self.lbl_flash)
        m_layout.addWidget(self.bar_flash)
        layout.addWidget(mem_card)

        layout.addStretch(1)

    @staticmethod
    def _mk_val() -> QLabel:
        lbl = QLabel("—")
        lbl.setObjectName("hwVal")
        lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        lbl.setWordWrap(True)
        lbl.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        return lbl

    @staticmethod
    def _set_combo_data(combo: QComboBox, value: str) -> None:
        idx = combo.findData(value)
        if idx >= 0:
            combo.setCurrentIndex(idx)

    def sync_protocol(self, value: str) -> None:
        if self.proto_combo.currentData() != value:
            self.proto_combo.blockSignals(True)
            self._set_combo_data(self.proto_combo, value)
            self.proto_combo.blockSignals(False)

    def set_palette(self, palette: ThemePalette, icons: Dict[str, QIcon]) -> None:
        self._palette = palette
        self._icons = icons
        self.btn_check.setIcon(icons["link_white"])
        self.btn_erase.setIcon(icons["erase"])
        self.btn_reset.setIcon(icons["reset"])
        self.btn_halt.setIcon(icons["halt"])
        self.btn_resume.setIcon(icons["build"])
        self.update_status(self._last_status)

    def set_checking(self) -> None:
        p = self._palette
        self.badge.setText("● Checking...")
        self.badge.setStyleSheet(
            f"color: {p.warning}; background-color: {p.warning_bg}; "
            f"border: 1px solid {p.warning}; font-weight: 600; font-size: 8.75pt; "
            "padding: 5px 8px; border-radius: 5px;"
        )
        self.btn_check.setEnabled(False)

    def update_status(self, status: HardwareStatus) -> None:
        self._last_status = status
        self.btn_check.setEnabled(True)
        p = self._palette

        if status.state == "CONNECTED":
            fg, bg = p.success, p.success_bg
        elif status.state in ("ARM_MODE", "DRIVER_MISSING", "PERMISSION_DENIED", "NO_TARGET"):
            fg, bg = p.warning, p.warning_bg
        else:
            fg, bg = p.error, p.error_bg

        self.badge.setText(f"● {status.summary}")
        self.badge.setStyleSheet(
            f"color: {fg}; background-color: {bg}; border: 1px solid {fg}; "
            "font-weight: 600; font-size: 8.75pt; padding: 5px 8px; border-radius: 5px;"
        )

        self.val_probe.setText(status.probe_name or "—")
        self.val_chip.setText(status.chip_name or "—")
        self.val_chipid.setText(status.chip_id or "—")
        self.val_flash.setText(status.flash_size or "—")
        self.val_uid.setText(status.uid or "—")
        self.val_prot.setText(status.read_protected or "—")
        self.val_isa.setText(status.isa or "—")
        self.val_com.setText(status.com_port or "—")

        show_diag = status.state in ("ARM_MODE", "DRIVER_MISSING", "PERMISSION_DENIED", "NO_TARGET") and bool(status.detail)
        self.diag_label.setVisible(show_diag)
        if show_diag:
            self.diag_label.setText(status.detail)
            self.diag_label.setStyleSheet(
                f"color: {p.fg_secondary}; background-color: {p.warning_bg}; "
                f"border: 1px solid {p.warning}; border-radius: 5px; padding: 6px; font-size: 8.25pt;"
            )
        self.btn_switch_rv.setVisible(status.state == "ARM_MODE")

    def set_busy(self, busy: bool) -> None:
        for b in (self.btn_erase, self.btn_reset, self.btn_halt, self.btn_resume, self.btn_unprotect, self.btn_switch_rv):
            b.setEnabled(not busy)

    def _bar_style(self, pct: float) -> str:
        p = self._palette
        if pct >= 85.0:
            chunk = p.error
        elif pct >= 70.0:
            chunk = p.warning
        else:
            chunk = p.success
        return f"QProgressBar::chunk {{ background-color: {chunk}; border-radius: 3px; }}"

    def update_memory(
        self,
        ram_pct: float,
        ram_used: int,
        ram_total: int,
        flash_pct: float,
        flash_used: int,
        flash_total: int,
    ) -> None:
        self.lbl_ram.setText(f"RAM: {ram_used} / {ram_total} B")
        self.bar_ram.setValue(int(round(min(100.0, ram_pct))))
        self.bar_ram.setFormat(f"{ram_pct:.1f}%")
        self.bar_ram.setStyleSheet(self._bar_style(ram_pct))

        self.lbl_flash.setText(f"Flash: {flash_used} / {flash_total} B")
        self.bar_flash.setValue(int(round(min(100.0, flash_pct))))
        self.bar_flash.setFormat(f"{flash_pct:.1f}%")
        self.bar_flash.setStyleSheet(self._bar_style(flash_pct))

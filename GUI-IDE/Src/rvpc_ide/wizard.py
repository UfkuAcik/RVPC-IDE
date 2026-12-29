"""New RVPC (CH32V003) Project Wizard with ready-to-compile PlatformIO templates."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Dict, Optional

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .tools import find_project_root


def safe_parent_dir_for_new_project(current_dir: str, fallback_dir: str = "") -> str:
    """Never default a new project inside an existing PlatformIO project (prevents nested soup)."""
    candidate = current_dir or fallback_dir or os.getcwd()
    proj_root = find_project_root(candidate)
    if proj_root:
        parent = os.path.dirname(os.path.normpath(proj_root))
        if parent and os.path.isdir(parent):
            return parent
    if os.path.isdir(candidate):
        return os.path.normpath(candidate)
    if fallback_dir and os.path.isdir(fallback_dir):
        return os.path.normpath(fallback_dir)
    return os.getcwd()

TEMPLATES: Dict[str, Dict[str, str]] = {
    "rvpc_hal": {
        "label": "RVPC HAL App (VGA 640x480 + PS/2 + Buzzer)",
        "desc": "Clean-room rvpc_hal project (zero-jitter 640x480@60Hz VGA, PS/2 Set-2 keyboard, non-blocking buzzer).",
        "main_c": """#include <rvpc_hal.h>

int main(void) {
    rvpc_hal_init();

    rvpc_vga_clear(' ');
    rvpc_vga_draw_box(0, 0, RVPC_VGA_ROWS, RVPC_VGA_COLS);
    rvpc_vga_puts(1, 2, "RVPC HAL READY");
    rvpc_vga_puts(3, 2, "PRESS ANY PS/2 KEY...");

    while (1) {
        rvpc_buzzer_update();

        rvpc_key_event_t evt;
        while (rvpc_ps2_poll(&evt)) {
            if (evt.pressed) {
                uint16_t freq = rvpc_buzzer_key_freq(evt.scancode, evt.ascii);
                rvpc_buzzer_tone(freq, 60);
                rvpc_vga_printf(5, 2, "SC:%02X KEY:%c %4uHz  ",
                                (uint32_t)evt.scancode,
                                (evt.ascii >= 0x20 && evt.ascii <= 0x7E) ? evt.ascii : '.',
                                (uint32_t)freq);
            }
        }
    }
}
""",
    },
    "blank": {
        "label": "Blank CH32V003 (Minimal)",
        "desc": "Minimal noneos-sdk project with clock, delay, and interrupt stubs.",
        "main_c": """#include <ch32v00x.h>
#include <debug.h>

void NMI_Handler(void)       __attribute__((interrupt("WCH-Interrupt-fast")));
void HardFault_Handler(void) __attribute__((interrupt("WCH-Interrupt-fast")));

int main(void) {
    NVIC_PriorityGroupConfig(NVIC_PriorityGroup_1);
    SystemCoreClockUpdate();
    Delay_Init();

    while (1) {
        Delay_Ms(500);
    }
}

void NMI_Handler(void) {}
void HardFault_Handler(void) {
    while (1) {}
}
""",
    },
    "gpio_blink": {
        "label": "GPIO / LED Blink (PC0)",
        "desc": "Toggles PC0 push-pull output every 500 ms. Silent (does not drive buzzer on PC4).",
        "main_c": """#include <ch32v00x.h>
#include <debug.h>

#define LED_PORT GPIOC
#define LED_PIN  GPIO_Pin_0

void NMI_Handler(void)       __attribute__((interrupt("WCH-Interrupt-fast")));
void HardFault_Handler(void) __attribute__((interrupt("WCH-Interrupt-fast")));

int main(void) {
    NVIC_PriorityGroupConfig(NVIC_PriorityGroup_1);
    SystemCoreClockUpdate();
    Delay_Init();

    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOC, ENABLE);
    GPIO_InitTypeDef cfg = {0};
    cfg.GPIO_Mode = GPIO_Mode_Out_PP;
    cfg.GPIO_Pin = LED_PIN;
    cfg.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(LED_PORT, &cfg);

    uint8_t state = 0;
    while (1) {
        state ^= 1;
        GPIO_WriteBit(LED_PORT, LED_PIN, state ? Bit_SET : Bit_RESET);
        Delay_Ms(500);
    }
}

void NMI_Handler(void) {}
void HardFault_Handler(void) {
    while (1) {}
}
""",
    },
    "buzzer": {
        "label": "Buzzer Melody (PC4)",
        "desc": "Drives the onboard RVPC piezo buzzer connected to PC4 with simple square waves.",
        "main_c": """#include <ch32v00x.h>
#include <debug.h>

#define BUZZER_PORT GPIOC
#define BUZZER_PIN  GPIO_Pin_4

void NMI_Handler(void)       __attribute__((interrupt("WCH-Interrupt-fast")));
void HardFault_Handler(void) __attribute__((interrupt("WCH-Interrupt-fast")));

static void Beep(uint16_t freq_hz, uint16_t duration_ms) {
    if (freq_hz == 0) {
        Delay_Ms(duration_ms);
        return;
    }
    uint32_t half_period_us = 500000UL / freq_hz;
    uint32_t cycles = ((uint32_t)freq_hz * duration_ms) / 1000UL;
    for (uint32_t i = 0; i < cycles; i++) {
        GPIO_WriteBit(BUZZER_PORT, BUZZER_PIN, Bit_SET);
        Delay_Us(half_period_us);
        GPIO_WriteBit(BUZZER_PORT, BUZZER_PIN, Bit_RESET);
        Delay_Us(half_period_us);
    }
}

int main(void) {
    NVIC_PriorityGroupConfig(NVIC_PriorityGroup_1);
    SystemCoreClockUpdate();
    Delay_Init();

    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOC, ENABLE);
    GPIO_InitTypeDef cfg = {0};
    cfg.GPIO_Mode = GPIO_Mode_Out_PP;
    cfg.GPIO_Pin = BUZZER_PIN;
    cfg.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(BUZZER_PORT, &cfg);
    GPIO_WriteBit(BUZZER_PORT, BUZZER_PIN, Bit_RESET);

    Delay_Ms(400);
    while (1) {
        Beep(1000, 150);
        Delay_Ms(100);
        Beep(1500, 150);
        Delay_Ms(1500);
    }
}

void NMI_Handler(void) {}
void HardFault_Handler(void) {
    while (1) {}
}
""",
    },
    "vga_starter": {
        "label": "VGA Signal Timing Starter",
        "desc": "Starter project preconfigured with 48 MHz HSI and AFIO remap for RVPC VGA experiments.",
        "main_c": """#include <ch32v00x.h>
#include <debug.h>

// Olimex RVPC VGA pins:
//   VGA_DATA  = PC2
//   VGA_HSYNC = PC1
//   VGA_VSYNC = PA1 (requires disabling HSE + PA1/2 remap)

void NMI_Handler(void)       __attribute__((interrupt("WCH-Interrupt-fast")));
void HardFault_Handler(void) __attribute__((interrupt("WCH-Interrupt-fast")));

int main(void) {
    NVIC_PriorityGroupConfig(NVIC_PriorityGroup_1);
    SystemCoreClockUpdate();
    Delay_Init();

    RCC_HSEConfig(RCC_HSE_OFF);
    GPIO_PinRemapConfig(GPIO_Remap_PA1_2, DISABLE);
    RCC_APB2PeriphClockCmd(
        RCC_APB2Periph_AFIO | RCC_APB2Periph_GPIOA | RCC_APB2Periph_GPIOC,
        ENABLE
    );

    // TODO: Initialize TIM1/TIM2/SPI for VGA signal output
    while (1) {
        Delay_Ms(100);
    }
}

void NMI_Handler(void) {}
void HardFault_Handler(void) {
    while (1) {}
}
""",
    },
}


def generate_project(
    parent_dir: str,
    project_name: str,
    template_key: str,
    upload_protocol: str = "wlink",
) -> str:
    """Create a new PlatformIO RVPC project directory and return its path."""
    tpl = TEMPLATES[template_key]
    env_name = re.sub(r"[^A-Za-z0-9_]", "_", project_name).strip("_") or "rvpc_app"
    proj_dir = Path(parent_dir) / project_name
    src_dir = proj_dir / "src"
    src_dir.mkdir(parents=True, exist_ok=False)

    hal_extra = ""
    if template_key == "rvpc_hal":
        for rel in ("../hal", "../../hal"):
            cand = (proj_dir / rel / "rvpc_hal" / "library.json").resolve()
            if cand.is_file():
                hal_extra = (
                    f"lib_extra_dirs = {rel}\n"
                    "lib_deps = rvpc_hal\n"
                    "lib_archive = no\n"
                )
                break
        if not hal_extra:
            hal_extra = (
                "; Point this to the folder containing rvpc_hal:\n"
                "lib_extra_dirs = ../../hal\n"
                "lib_deps = rvpc_hal\n"
                "lib_archive = no\n"
            )

    ini_content = (
        "; PlatformIO Project Configuration File for Olimex RVPC (CH32V003)\n\n"
        f"[env:{env_name}]\n"
        "platform = https://github.com/Community-PIO-CH32V/platform-ch32v.git\n"
        "board = genericCH32V003J4M6\n"
        "framework = noneos-sdk\n"
        f"upload_protocol = {upload_protocol}\n"
        f"{hal_extra}"
    )
    (proj_dir / "platformio.ini").write_text(ini_content, encoding="utf-8")
    (src_dir / "main.c").write_text(tpl["main_c"], encoding="utf-8")
    return str(proj_dir)


class NewProjectDialog(QDialog):
    def __init__(self, default_dir: str, default_protocol: str = "wlink", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("New RVPC Project")
        self.setMinimumWidth(480)
        self.created_project_dir = ""

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        form = QFormLayout()
        form.setSpacing(8)

        self.name_input = QLineEdit("rvpc_app")
        form.addRow("Project Name:", self.name_input)

        dir_row = QHBoxLayout()
        self.dir_input = QLineEdit(default_dir)
        btn_browse = QPushButton("Browse...")
        btn_browse.clicked.connect(self._browse)
        dir_row.addWidget(self.dir_input, 1)
        dir_row.addWidget(btn_browse)
        form.addRow("Location:", dir_row)

        self.tpl_combo = QComboBox()
        for key, meta in TEMPLATES.items():
            self.tpl_combo.addItem(meta["label"], key)
        self.tpl_combo.currentIndexChanged.connect(self._update_desc)
        form.addRow("Template:", self.tpl_combo)

        self.proto_combo = QComboBox()
        self.proto_combo.addItem("wlink (Recommended)", "wlink")
        self.proto_combo.addItem("minichlink", "minichlink")
        idx = self.proto_combo.findData(default_protocol if default_protocol in ("wlink", "minichlink") else "wlink")
        if idx >= 0:
            self.proto_combo.setCurrentIndex(idx)
        form.addRow("Upload Protocol:", self.proto_combo)

        layout.addLayout(form)

        self.desc_label = QLabel("")
        self.desc_label.setWordWrap(True)
        self.desc_label.setStyleSheet("opacity: 0.8; padding: 4px 2px;")
        layout.addWidget(self.desc_label)
        self._update_desc()

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Create Project")
        buttons.accepted.connect(self._on_create)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _browse(self) -> None:
        chosen = QFileDialog.getExistingDirectory(self, "Select Parent Directory", self.dir_input.text())
        if chosen:
            self.dir_input.setText(chosen)

    def _update_desc(self) -> None:
        key = self.tpl_combo.currentData()
        self.desc_label.setText(TEMPLATES.get(key, {}).get("desc", ""))

    def _on_create(self) -> None:
        name = self.name_input.text().strip()
        parent_dir = self.dir_input.text().strip()
        if not name or not re.match(r"^[A-Za-z0-9._-]+$", name):
            QMessageBox.warning(self, "Invalid Name", "Use letters, digits, '-', '_' or '.' for the project name.")
            return
        if not parent_dir or not os.path.isdir(parent_dir):
            QMessageBox.warning(self, "Invalid Location", "Please choose an existing parent directory.")
            return
        existing_root = find_project_root(parent_dir)
        if existing_root:
            safe_dir = os.path.dirname(os.path.normpath(existing_root))
            ans = QMessageBox.warning(
                self,
                "Inside Existing Project",
                f"The selected location is inside an existing project:\n{existing_root}\n\n"
                f"Create '{name}' next to it instead?\n{safe_dir}",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Yes,
            )
            if ans != QMessageBox.StandardButton.Yes:
                return
            parent_dir = safe_dir
            self.dir_input.setText(parent_dir)
        target = os.path.join(parent_dir, name)
        if os.path.exists(target):
            QMessageBox.warning(self, "Exists", f"Folder already exists:\n{target}")
            return
        try:
            self.created_project_dir = generate_project(
                parent_dir=parent_dir,
                project_name=name,
                template_key=self.tpl_combo.currentData(),
                upload_protocol=self.proto_combo.currentData(),
            )
        except Exception as exc:
            QMessageBox.critical(self, "Error", f"Could not create project:\n{exc}")
            return
        self.accept()

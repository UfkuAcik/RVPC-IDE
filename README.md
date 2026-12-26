# RVPC (Olimex Retro-Computer) IDE & Toolkit

Welcome to **RVPC IDE v2.0**, a modern, lightweight **PySide6 (Qt6)** development environment for the **Olimex RVPC** retro-computer board based on the **CH32V003** RISC-V microcontroller.

## Table of Contents
- [Screenshots](#-screenshots)
- [Features](#-features)
- [Keyboard Shortcuts](#-keyboard-shortcuts)
- [Quick Start](#-quick-start)
- [Documentation](#-documentation)
- [Licenses & Dependencies](#️-licenses--dependencies)

---

## 📸 Screenshots

![RVPC IDE v2.0 — Dark+ Theme](./Screenshots/IDE-v2-dark.png)
*RVPC IDE v2.0 in Dark+ theme: multi-project Explorer tree with open-file indicators (`●`), visible per-tab and breadcrumb close buttons (`×`), synchronized line numbers, live WCH-LinkE status pill, and colorized PlatformIO build output.*

| Matrix Rain (Animated) + Hardware Panel | Amber Retro CRT |
|---|---|
| ![RVPC IDE — Matrix Rain Theme](./Screenshots/IDE-v2-matrix.png) | ![RVPC IDE — Amber Retro CRT Theme](./Screenshots/IDE-v2-amber.png) |

---

## ✨ Features

- **Modern Qt6 (PySide6) Interface with 9 Themes:** Includes **Dark+**, **Light**, **Matrix Rain (Animated)** *(30 FPS optical-bloom Katakana digital rain with pause/resume toggle)*, **Cyberpunk Neon**, **Amber Retro CRT**, **Dracula**, **Nord Frost**, **Monokai Pro**, and **Oceanic Teal**. Crisp vector icons, unified toolbar styling, customizable monospace fonts with zoom (`Ctrl++` / `Ctrl+-` / `Ctrl+0`), and persistent settings/layout.
- **Fast Multi-Tab Code Editor:** Single-pass syntax highlighting for C/C++, RISC-V Assembly (`.S`/`.s`), `platformio.ini`, JSON, and Markdown — handles large headers like `chardefs.h` (85 KB) with zero typing lag. Includes synchronized line numbers, bracket matching, smart auto-indent, `Ctrl+/` comment toggle, `Ctrl+F` / `Ctrl+H` Find & Replace, `Ctrl+G` Go to Line, always-visible `×` close buttons on every tab and breadcrumb bar, unsaved-change prompts, and exact line-ending preservation.
- **Lazy-Loaded Multi-Project Explorer:** Each PlatformIO project sits cleanly in its own top-level root node (`PROJECTS (N)`) with open-file indicators (`●`), nested-project protection in the New Project wizard, live filename filtering, right-click file management (`New File`, `New Folder`, `Rename`, `Delete`, `Copy Path`, `Reveal in Explorer`, `Set as Active Project`), and direct **`Close Project`** / **`Close Open Files in Project`** / **`Close File`** actions.
- **Smart WCH-LinkE & CH32V003 Manager:**
  - Supports **`wlink`** *(recommended)*, **`minichlink`**, and **PlatformIO default** upload protocols (fixes OpenOCD crashes on WinUSB-backed probes for official Olimex demos like `Demo-VGA`).
  - Live chip info: Probe firmware version, Chip name/ID, Flash size, UID, Read Protection, ISA, and UART COM port.
  - One-click **Erase Flash**, **Reset**, **Halt**, **Resume**, **Unprotect**, and **ARM (`1A86:8012`) → RISC-V (`1A86:8010`)** mode switch.
- **Build Diagnostics & Memory Telemetry:** Colorized PlatformIO output with clickable compiler links, dedicated **Problems** panel, cancel/stop button with process-tree kill, and live **RAM (2 KB)** / **Flash (16 KB)** progress bars.
- **Integrated Serial Monitor & SDI Debug:** Built-in UART Serial Monitor (`pyserial`) with WCH-Link COM auto-detection, auto-suspend/resume during flashing, plus single-wire SDI debug output (`wlink sdi-print` / `minichlink -T`).
- **New Project Wizard:** Ready-to-compile CH32V003 templates (`Blank CH32V003`, `GPIO / LED Blink`, `Buzzer Melody`, `VGA Signal Timing Starter`).

---

## ⌨️ Keyboard Shortcuts

| Shortcut | Action |
|---|---|
| `F7` | Build active project |
| `F5` | Verify connection, build & flash |
| `Shift+F5` | Stop running build/flash task |
| `Ctrl+S` / `Ctrl+Shift+S` | Save file / Save all |
| `Ctrl+W` | Close active file tab |
| `Ctrl+Shift+N` | New RVPC project wizard |
| `Ctrl+F` / `Ctrl+H` | Find / Replace |
| `Ctrl+G` | Go to line |
| `Ctrl+/` | Toggle line comment |
| `Ctrl+B` / `Ctrl+J` | Toggle sidebar / bottom panel |
| `Ctrl+=` / `Ctrl+-` / `Ctrl+0` | Zoom editor in / out / reset |

---

## 🚀 Quick Start

### Windows
1. Clone or download this repository.
2. Install Python dependencies (once):
   ```powershell
   pip install -r GUI-IDE/requirements.txt
   ```
3. Double-click **`GUI-IDE/Run-IDE.bat`**. It launches silently via `pythonw.exe` with no lingering terminal window *(errors still show in a console if a dependency is missing)*.
4. On Windows, bind **WinUSB** to WCH-LinkE Interface 0 (`1A86:8010`) using [Zadig](https://zadig.akeo.ie/).

### Linux
1. Clone or download this repository and run the setup script (creates a PEP 668-safe `.venv`, installs `PySide6`, `pyserial`, and PlatformIO, optionally installs `99-wch-link.rules` udev rules + `.desktop` launcher, and builds `minichlink` if `gcc` + `libusb-1.0` headers are installed):
   ```bash
   chmod +x GUI-IDE/setup-linux.sh GUI-IDE/run-ide.sh
   ./GUI-IDE/setup-linux.sh
   ```
2. Launch RVPC IDE (detaches cleanly from the terminal; pass `--foreground` to see stdout):
   ```bash
   ./GUI-IDE/run-ide.sh
   ```
   *(If you prefer manual udev installation, copy `GUI-IDE/linux/99-wch-link.rules` to `/etc/udev/rules.d/` and run `sudo udevadm control --reload-rules && sudo udevadm trigger`.)*

### Using the IDE
- Use **File → Open Workspace** (or **File → New RVPC Project**) to open a project.
- Click **Build** (`F7`), **Flash** (`F5`), or manage your CH32V003 from the **Hardware** sidebar tab.

---

## 📖 Documentation

For complete wiring instructions, WCH-LinkE RISC-V mode & driver setup, pinout reference, and troubleshooting, see [PROGRAMMING_GUIDE.md](./Project-Docs/PROGRAMMING_GUIDE.md).

---

## ⚖️ Licenses & Dependencies

This project is released under the **MIT License**. See [LICENSE](./LICENSE) for details.

- **PySide6 (Qt for Python)** & **pyserial**: Used for the GUI and UART Serial Monitor (`pip install -r GUI-IDE/requirements.txt`).
- **PlatformIO Core** (Apache 2.0): Invoked via CLI subprocess for compiling CH32V003 projects.
- **wlink** & **minichlink** (MIT): Invoked via CLI subprocess to communicate with the WCH-LinkE programmer and CH32V003 MCU.

---

## Support / Donate

Enjoying this project? Instead of buying me a coffee, please consider supporting LÖSEV (Foundation for Children with Leukemia) with a donation.

- [Donate to LÖSEV (English)](https://www.losev.org.tr/en)
- [Donate to LÖSEV (Direct Page — TR)](https://www.losev.org.tr/bagis)

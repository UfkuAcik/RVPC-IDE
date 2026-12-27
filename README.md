# RVPC IDE — Dedicated Studio for the Olimex RVPC (CH32V003)

A fast, focused, all-in-one **PySide6 (Qt6)** desktop IDE built **exclusively for the Olimex RVPC** retro-computer (`CH32V003` RISC-V microcontroller).

## 💡 Why RVPC IDE?

Programming the Olimex RVPC inside **VS Code** quickly becomes frustrating:

- **Bloated & slow to launch:** Spinning up VS Code with heavy embedded extensions just to tweak a 16 KB microcontroller program wastes time and memory.
- **Visually cluttered with unrelated work:** Your RVPC firmware sits side-by-side in the same editor, extensions list, and recent projects as your web, Python, or day-job repositories.
- **Painful manual toolchain setup:** Normally you have to install VS Code, PlatformIO extensions, WCH RISC-V platforms, `wlink`/`minichlink`, and serial monitors separately before writing your first line of code.

**RVPC IDE solves all of that.** It gives you a **clean, sophisticated, dedicated workspace solely for the Olimex RVPC** that opens in a flash and bundles everything under one roof — code editor, multi-project explorer, PlatformIO compiler, WCH-LinkE flasher & chip controls, RAM/Flash telemetry, UART Serial Monitor, SDI Debug, and 9 themes.

**Just clone and run:** on first launch, **`Run-IDE.bat`** (Windows) or **`./run-ide.sh`** (Linux) **automatically creates an isolated `.venv` and installs every required library (`PySide6`, `pyserial`, `PlatformIO`, and the `CH32V` platform)** with zero manual `pip` juggling.

## Table of Contents
- [Hardware & Wiring](#-hardware--wiring)
- [Screenshots](#-screenshots)
- [Features](#-features)
- [Keyboard Shortcuts](#-keyboard-shortcuts)
- [Quick Start (Clone & Run)](#-quick-start)
- [Documentation](#-documentation)
- [Licenses & Dependencies](#️-licenses--dependencies)

---

## 🔌 Hardware & Wiring

<table>
  <tr>
    <td width="270" align="center">
      <img src="./Screenshots/olimex-rvpc-board.jpg" width="240" alt="Olimex RVPC Board" /><br/>
      <sub><b>Olimex RVPC (CH32V003)</b><br/>Photo: Olimex Ltd (CC BY-SA 4.0)</sub>
    </td>
    <td>
      <b>Target Board Specs</b>
      <ul>
        <li><b>MCU:</b> WCH CH32V003 (32-bit RISC-V, 48 MHz)</li>
        <li><b>Memory:</b> 16 KB Flash • 2 KB SRAM</li>
        <li><b>Outputs:</b> VGA (DB-15), Piezo Buzzer (<code>PC4</code>)</li>
        <li><b>Input:</b> PS/2 Keyboard (shares <code>PD1</code> with <code>PGM</code>)</li>
        <li><b>Power:</b> 5V DC Only (<code>PWR_JACK1</code>)</li>
        <li><b>Programmer:</b> WCH-LinkE in <b>RISC-V mode</b> (<code>1A86:8010</code>)</li>
      </ul>
    </td>
  </tr>
</table>

![WCH-LinkE to Olimex RVPC Wiring Diagram](./Screenshots/wch-linke-rvpc-wiring.svg)

| WCH-LinkE Pin | Olimex RVPC Pin | Required? | Notes |
|---|---|---|---|
| **`SWDIO`** | **`PGM`** (`PD1`) | ✅ Yes | Single-wire debug/programming (SDI) |
| **`GND`** | **`GND`** | ✅ Yes | Common ground reference |
| **`5V`** | **`PWR_JACK1`** (`5V DC`) | Optional | **Only** if no external 5V DC adapter is plugged in |

> **Before flashing:** Unplug the **PS/2 keyboard** (`PD1` is shared with `PGM`), keep the WCH-LinkE in **RISC-V mode (`1A86:8010`)**, and **never double-power** the board from both a 5V DC adapter and the WCH-LinkE `5V` pin.

---

## 📸 Screenshots

![RVPC IDE v2.0 — Dark+ Theme](./Screenshots/IDE-v2-dark.png)
*RVPC IDE v2.0 in Dark+ theme: multi-project Explorer tree with open-file indicators (`●`), visible per-tab and breadcrumb close buttons (`×`), synchronized line numbers, live WCH-LinkE status pill, and colorized PlatformIO build output.*

| Matrix Rain (Animated) + Hardware Panel | Amber Retro CRT |
|---|---|
| ![RVPC IDE — Matrix Rain Theme](./Screenshots/IDE-v2-matrix.png) | ![RVPC IDE — Amber Retro CRT Theme](./Screenshots/IDE-v2-amber.png) |

---

## ✨ Features

- **Zero-Friction Auto-Setup:** First run automatically creates `GUI-IDE/.venv` and installs `PySide6`, `pyserial`, `PlatformIO Core`, and the `platform-ch32v` toolchain — subsequent launches are instant and silent.
- **Modern Qt6 (PySide6) Interface with 9 Themes:** Includes **Dark+**, **Light**, **Matrix Rain (Animated)** *(30 FPS optical-bloom Katakana digital rain with pause/resume toggle)*, **Cyberpunk Neon**, **Amber Retro CRT**, **Dracula**, **Nord Frost**, **Monokai Pro**, and **Oceanic Teal**. Crisp vector icons, unified toolbar styling, customizable monospace fonts with zoom (`Ctrl++` / `Ctrl+-` / `Ctrl+0`), and persistent settings/layout.
- **Fast Multi-Tab Code Editor:** Single-pass syntax highlighting for C/C++, RISC-V Assembly (`.S`/`.s`), `platformio.ini`, JSON, and Markdown — handles large headers like `chardefs.h` (85 KB) with zero typing lag. Includes synchronized line numbers, bracket matching, smart auto-indent, `Ctrl+/` comment toggle, `Ctrl+F` / `Ctrl+H` Find & Replace, `Ctrl+G` Go to Line, always-visible `×` close buttons on every tab and breadcrumb bar, unsaved-change prompts, and exact line-ending preservation.
- **Lazy-Loaded Multi-Project Explorer:** Each PlatformIO project sits cleanly in its own top-level root node (`PROJECTS (N)`) with open-file indicators (`●`), nested-project protection in the New Project wizard, live filename filtering, right-click file management (`New File`, `New Folder`, `Rename`, `Delete`, `Copy Path`, `Reveal in Explorer`, `Set as Active Project`), and direct **`Close Project`** / **`Close Open Files in Project`** / **`Close File`** actions.
- **Smart WCH-LinkE & CH32V003 Manager:**
  - Supports **`wlink`** *(recommended)*, **`minichlink`**, and **PlatformIO default** upload protocols (fixes OpenOCD crashes on WinUSB-backed probes for official Olimex demos like `Demo-VGA`).
  - Live chip info: Probe firmware version, Chip name/ID, Flash size, UID, Read Protection, ISA, and UART COM port.
  - One-click **Erase Flash**, **Reset**, **Halt**, **Resume**, **Unprotect**, and **ARM (`1A86:8012`) → RISC-V (`1A86:8010`)** mode switch.
- **Build Diagnostics & Memory Telemetry:** Colorized PlatformIO output with clickable compiler links, dedicated **Problems** panel, cancel/stop button with process-tree kill, and live **RAM (2 KB)** / **Flash (16 KB)** progress bars.
- **Integrated Serial Monitor & SDI Debug:** Built-in UART Serial Monitor (`pyserial`) with WCH-Link COM auto-detection, auto-suspend/resume during flashing, plus single-wire SDI debug output (`wlink sdi-print` / `minichlink -T`).
- **New Project Wizard:** Ready-to-compile CH32V003 templates (`Blank CH32V003`, `GPIO / LED Blink`, `Buzzer Melody`, `VGA Signal Timing Starter`) configured with the full `platform-ch32v` Git URL so projects compile cleanly on any machine.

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

> **Only prerequisite:** **Python 3.9+** *(with `python3-venv` on Debian/Ubuntu)*. Everything else installs automatically on first launch.

### Windows
1. Clone or download this repository.
2. Double-click **`GUI-IDE/Run-IDE.bat`**.
   - **First run:** automatically creates `GUI-IDE\.venv`, installs `PySide6`, `pyserial`, `PlatformIO`, and the `CH32V` platform, then launches the IDE.
   - **Every run after:** opens **instantly and silently** via `pythonw.exe` with no lingering terminal window.
3. One-time USB driver step: bind **WinUSB** to WCH-LinkE **Interface 0** (`1A86:8010`) using [Zadig](https://zadig.akeo.ie/). *(See the [Programming Guide](./Project-Docs/PROGRAMMING_GUIDE.md) if your probe is still in ARM mode `1A86:8012`.)*

### Linux
1. Clone or download this repository.
2. Run either:
   - **`./GUI-IDE/setup-linux.sh`** *(recommended once)* — creates `.venv`, installs all Python deps + `CH32V` platform, installs `99-wch-link.rules` udev rules for non-root USB access, adds an application menu `.desktop` entry, and builds native `minichlink` if `gcc` + `libusb-1.0` headers are installed.
   - Or directly **`./GUI-IDE/run-ide.sh`** — auto-bootstraps `.venv`, dependencies, and `CH32V` platform on first run, then detaches cleanly from the terminal *(pass `--foreground` for console logs)*.

### Start Coding
- Click **File → New RVPC Project** (`Ctrl+Shift+N`) to spin up a fresh project from a template, or **File → Open Workspace** to open an existing Olimex demo (like `Demo-VGA`).
- Hit **Build** (`F7`) or **Flash** (`F5`).

---

## 📖 Documentation

For complete wiring instructions, WCH-LinkE RISC-V mode & driver setup, pinout reference, and troubleshooting, see [PROGRAMMING_GUIDE.md](./Project-Docs/PROGRAMMING_GUIDE.md).

---

## ⚖️ Licenses & Dependencies

This project is released under the **MIT License**. See [LICENSE](./LICENSE) for details.

- **PySide6 (Qt for Python)** & **pyserial**: GUI and UART Serial Monitor (auto-installed into `GUI-IDE/.venv` from `requirements.txt`).
- **PlatformIO Core** (Apache 2.0): Auto-installed and invoked via CLI subprocess for compiling CH32V003 projects.
- **wlink** & **minichlink** (MIT): Used via CLI subprocess to communicate with the WCH-LinkE programmer and CH32V003 MCU.

---

## Support / Donate

Enjoying this project? Instead of buying me a coffee, please consider supporting LÖSEV (Foundation for Children with Leukemia) with a donation.

- [Donate to LÖSEV (English)](https://www.losev.org.tr/en)
- [Donate to LÖSEV (Direct Page — TR)](https://www.losev.org.tr/bagis)

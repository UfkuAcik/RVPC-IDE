# RVPC IDE — Dedicated Studio for the Olimex RVPC (CH32V003)

A fast, focused, all-in-one **PySide6 (Qt6)** desktop IDE built **exclusively for the Olimex RVPC** retro-computer (`CH32V003` RISC-V microcontroller).

## 💡 Why RVPC IDE?

Programming the Olimex RVPC inside **VS Code** quickly becomes frustrating:

- **Bloated & slow to launch:** Spinning up VS Code with heavy embedded extensions just to tweak a 16 KB microcontroller program wastes time and memory.
- **Visually cluttered with unrelated work:** Your RVPC firmware sits side-by-side in the same editor, extensions list, and recent projects as your web, Python, or day-job repositories.
- **Painful manual toolchain setup:** Normally you have to install VS Code, PlatformIO extensions, WCH RISC-V platforms, `wlink`/`minichlink`, and serial monitors separately before writing your first line of code.

**RVPC IDE solves all of that.** It gives you a **clean, sophisticated, dedicated workspace solely for the Olimex RVPC** that opens in a flash and bundles everything under one roof — code editor, multi-project explorer, PlatformIO compiler, WCH-LinkE `wlink`/`minichlink` flasher & chip controls, RAM/Flash telemetry, UART Serial Monitor, SDI Debug, and 9 themes.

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

<div align="center">

<table>
  <tr>
    <td width="270" align="center">
      <img src="./Screenshots/olimex-rvpc-board.jpg" width="240" alt="Olimex RVPC Board" /><br/>
      <sub><b>Olimex RVPC (CH32V003)</b><br/>Photo: Olimex Ltd (CC BY-SA 4.0)</sub>
    </td>
    <td align="left">
      <b>Target Board Specs</b>
      <ul>
        <li><b>MCU:</b> WCH CH32V003 (32-bit RISC-V, 48 MHz)</li>
        <li><b>Memory:</b> 16 KB Flash • 2 KB SRAM</li>
        <li><b>Outputs:</b> VGA (DB-15), Piezo Buzzer (<code>PC4</code>)</li>
        <li><b>Input:</b> PS/2 Keyboard</li>
        <li><b>Power:</b> 5V DC Barrel Jack (<code>PWR_JACK1</code>)</li>
        <li><b>Programmer:</b> WCH-LinkE in <b>RISC-V mode</b> (<code>1A86:8010</code>)</li>
      </ul>
    </td>
  </tr>
</table>

<br/>

<img src="./Screenshots/wch-linke-rvpc-wiring.svg" width="880" alt="WCH-LinkE to Olimex RVPC Wiring Diagram" />

<br/><br/>

<table>
  <thead>
    <tr>
      <th align="center">Source</th>
      <th align="center">Olimex RVPC Pin</th>
      <th align="center">Notes</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td align="center"><b>WCH-LinkE <code>SWDIO</code></b></td>
      <td align="center"><b><code>PGM</code> (<code>PD1</code>)</b></td>
      <td align="center">Single-wire debug/programming (SDI)</td>
    </tr>
    <tr>
      <td align="center"><b>WCH-LinkE <code>GND</code></b></td>
      <td align="center"><b><code>GND</code></b></td>
      <td align="center">Common ground reference</td>
    </tr>
    <tr>
      <td align="center"><b>5V DC Barrel Adapter</b></td>
      <td align="center"><b><code>PWR_JACK1</code> (<code>5V DC</code>)</b></td>
      <td align="center">Always power the RVPC via its barrel jack</td>
    </tr>
  </tbody>
</table>

<sub>Always power the Olimex RVPC via its <b>5V DC barrel jack (<code>PWR_JACK1</code>)</b> and connect <b>only <code>SWDIO</code> and <code>GND</code></b> from the WCH-LinkE (in <b>RISC-V mode <code>1A86:8010</code></b>).</sub>

</div>

---

## 📸 Screenshots

<div align="center">

<img src="./Screenshots/IDE-v2-dark.png" width="900" alt="RVPC IDE v2.0 — Dark+ Theme" /><br/>
<sub><i>RVPC IDE v2.0 in Dark+ theme: multi-project Explorer tree with open-file indicators (<code>●</code>), visible per-tab and breadcrumb close buttons (<code>×</code>), synchronized line numbers, live WCH-LinkE status pill, and colorized PlatformIO build output.</i></sub>

<br/><br/>

<table>
  <tr>
    <th align="center">Matrix Rain (Animated) + Hardware Panel</th>
    <th align="center">Amber Retro CRT</th>
  </tr>
  <tr>
    <td align="center"><img src="./Screenshots/IDE-v2-matrix.png" width="440" alt="RVPC IDE — Matrix Rain Theme" /></td>
    <td align="center"><img src="./Screenshots/IDE-v2-amber.png" width="440" alt="RVPC IDE — Amber Retro CRT Theme" /></td>
  </tr>
</table>

</div>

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

<div align="center">

<table>
  <thead>
    <tr>
      <th align="center">Shortcut</th>
      <th align="center">Action</th>
    </tr>
  </thead>
  <tbody>
    <tr><td align="center"><code>F7</code></td><td align="center">Build active project</td></tr>
    <tr><td align="center"><code>F5</code></td><td align="center">Verify connection, build &amp; flash</td></tr>
    <tr><td align="center"><code>Shift+F5</code></td><td align="center">Stop running build/flash task</td></tr>
    <tr><td align="center"><code>Ctrl+S</code> / <code>Ctrl+Shift+S</code></td><td align="center">Save file / Save all</td></tr>
    <tr><td align="center"><code>Ctrl+W</code></td><td align="center">Close active file tab</td></tr>
    <tr><td align="center"><code>Ctrl+Shift+N</code></td><td align="center">New RVPC project wizard</td></tr>
    <tr><td align="center"><code>Ctrl+F</code> / <code>Ctrl+H</code></td><td align="center">Find / Replace</td></tr>
    <tr><td align="center"><code>Ctrl+G</code></td><td align="center">Go to line</td></tr>
    <tr><td align="center"><code>Ctrl+/</code></td><td align="center">Toggle line comment</td></tr>
    <tr><td align="center"><code>Ctrl+B</code> / <code>Ctrl+J</code></td><td align="center">Toggle sidebar / bottom panel</td></tr>
    <tr><td align="center"><code>Ctrl+=</code> / <code>Ctrl+-</code> / <code>Ctrl+0</code></td><td align="center">Zoom editor in / out / reset</td></tr>
  </tbody>
</table>

</div>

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

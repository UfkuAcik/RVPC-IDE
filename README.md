# RVPC (Olimex Retro-Computer) IDE & Toolkit

> 🚧 **STATUS: UNDER DEVELOPMENT** 🚧  
> *Please note that this project is currently in the active development phase. Features and interfaces may be updated over time.*

Welcome to my custom development environment for the **RVPC (Olimex Retro-Computer)** board based on the CH32V003 microcontroller.

## Table of Contents
- [📸 Screenshots](#-screenshots)
- [⚡ Why Did I Build This?](#-why-did-i-build-this)
- [✨ Features](#-features)
- [🚀 Quick Start](#-quick-start)
- [📖 Documentation](#-documentation)
- [⚖️ Licenses & Dependencies](#️-licenses--dependencies)

---

## 📸 Screenshots

![RVPC IDE Interface](./Screenshots/IDE.png)
*A look at the RVPC IDE, featuring the file explorer, colored code editor, and live connection monitoring.*

---

## ⚡ Why Did I Build This?

I built this project specifically to provide a **much faster, lighter, and more straightforward workflow compared to VS Code**. 

Setting up VS Code with PlatformIO, installing heavy extensions, and configuring community-driven JSON files for a simple 10-cent microcontroller can be overwhelming and extremely slow. 

I wanted a zero-installation, blazing-fast solution where you just double-click a file and start writing code immediately. That's why I created this standalone Python IDE.

---

## ✨ Features

- **No Heavy IDEs Needed:** You don't need VS Code, Eclipse, or anything else. The entire development environment runs from a single, lightweight Python file (`rvpc_gui.py`).
- **Built-in Colored Editor:** A custom text editor with real-time C/C++ syntax highlighting (Regex-based, requiring zero `pip` installations).
- **Project Explorer:** A tree view on the left to easily navigate your source files and headers.
- **Smart Connection Checker:** Before flashing, the software automatically checks if your WCH-LinkE programmer and RVPC chip are successfully connected, preventing blind errors.
- **One-Click Flash:** Hit "Flash," and the IDE will auto-save your code, compile it using PlatformIO under the hood, and upload it to the chip in seconds.

---

## 🚀 Quick Start

1. Clone or download this repository.
2. Open the `GUI-IDE` folder and double-click **`Run-IDE.bat`** (Windows) or execute **`run-ide.sh`** (Mac/Linux).
3. Use the **"Select Folder"** button to open your project (e.g., `buzzer_test`).
4. Click **"Setup"** (only required on your very first run) to silently configure the compilers in the background.
5. Write your code, click **"Flash"**, and enjoy!

---

## 📖 Documentation

For detailed instructions on how to wire the RVPC board to the WCH-LinkE programmer safely, please refer to the [PROGRAMMING_GUIDE.md](./Project-Docs/PROGRAMMING_GUIDE.md).

*(Note: The programming guide is located inside the `Project-Docs` folder).*

---

## ⚖️ Licenses & Dependencies

This overall RVPC IDE & Toolkit project is open-source and released under the **MIT License**. Please see the `LICENSE` file for details.

The IDE itself relies entirely on the Python Standard Library. However, it acts as a frontend to manage the following external open-source tools:

- **PlatformIO Core**: Licensed under the **Apache License 2.0**. The IDE invokes PlatformIO via standard command-line (CLI) subprocess calls for compiling the code.
- **ch32v003fun & minichlink**: Created by CNLohr, licensed under the **MIT License**. These tools are used (via CLI invocation) to communicate with the WCH-LinkE programmer and flash the CH32V003 chip.

### Legal Compliance Note
Because these external tools are invoked externally via `subprocess` (command-line) calls and are not statically or dynamically linked into the Python source code, they are legally considered mere aggregations. This architecture ensures there are no viral license (e.g., GPL) conflicts, allowing the main IDE codebase to be safely and freely distributed under the MIT License.

---

## Support / Donate

Enjoying this project? Instead of buying me a coffee, please consider supporting LÖSEV (Foundation for Children with Leukemia) with a donation.

- [Donate to LÖSEV (English)](https://www.losev.org.tr/v6/en)
- [Donate to LÖSEV (Direct Page — TR)](https://www.losev.org.tr/bagis)

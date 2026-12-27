#!/usr/bin/env bash
set -euo pipefail

GUI_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$GUI_DIR/.venv"
VENV_PY="$VENV_DIR/bin/python"
VENV_PIO="$VENV_DIR/bin/pio"
CH32V_DIR="$HOME/.platformio/platforms/ch32v"
FOREGROUND=0

if [ "${1:-}" = "--foreground" ] || [ "${1:-}" = "-f" ]; then
    FOREGROUND=1
fi

RUN_PY=""
# Fast path 1: dedicated .venv already has all dependencies
if [ -x "$VENV_PY" ] && "$VENV_PY" -c "import PySide6, serial, platformio" >/dev/null 2>&1; then
    RUN_PY="$VENV_PY"
# Fast path 2: system python3 already has all dependencies
elif command -v python3 >/dev/null 2>&1 && python3 -c "import PySide6, serial, platformio" >/dev/null 2>&1; then
    RUN_PY="$(command -v python3)"
else
    # First-run automatic setup into .venv (PEP 668 safe)
    echo "============================================================================"
    echo "  RVPC IDE v2.0 - First-Time Automatic Setup"
    echo "  Installing PySide6, pyserial, PlatformIO and CH32V toolchain..."
    echo "  (This only happens once and takes about 1-2 minutes.)"
    echo "============================================================================"

    if ! command -v python3 >/dev/null 2>&1; then
        echo "[ERROR] python3 is not installed."
        echo "Install Python 3.9+ and python3-venv, then run this script again."
        exit 1
    fi

    if [ ! -x "$VENV_PY" ]; then
        echo "[1/3] Creating virtual environment at $VENV_DIR..."
        if ! python3 -m venv "$VENV_DIR"; then
            echo "[ERROR] Failed to create virtual environment."
            echo "On Debian/Ubuntu: sudo apt install python3-venv python3-pip"
            echo "On Fedora:        sudo dnf install python3-pip"
            echo "On Arch:          sudo pacman -S python python-pip"
            exit 1
        fi
    else
        echo "[1/3] Using existing virtual environment."
    fi

    echo "[2/3] Installing PySide6, pyserial and PlatformIO..."
    "$VENV_PY" -m pip install --upgrade pip --quiet
    "$VENV_PY" -m pip install -r "$GUI_DIR/requirements.txt"

    if [ ! -d "$CH32V_DIR" ]; then
        echo "[3/3] Installing CH32V003 PlatformIO platform..."
        if command -v git >/dev/null 2>&1; then
            "$VENV_PIO" pkg install -g -p "https://github.com/Community-PIO-CH32V/platform-ch32v.git" \
                || echo "[WARN] Could not pre-install CH32V platform; it will download on first Build."
        else
            "$VENV_PIO" pkg install -g -p "https://github.com/Community-PIO-CH32V/platform-ch32v/archive/refs/heads/main.zip" \
                || echo "[WARN] Could not pre-install CH32V platform; it will download on first Build."
        fi
    else
        echo "[3/3] CH32V003 PlatformIO platform already installed."
    fi

    if [ "$(uname -s)" = "Linux" ] && [ ! -f /etc/udev/rules.d/99-wch-link.rules ]; then
        echo ""
        echo "[TIP] For non-root WCH-LinkE USB access on Linux, run once:"
        echo "  $GUI_DIR/setup-linux.sh"
    fi
    RUN_PY="$VENV_PY"
fi

# Ensure .venv binaries and local minichlink are on PATH
export PATH="$VENV_DIR/bin:$GUI_DIR/Src/tools/minichlink:$PATH"

cd "$GUI_DIR/Src"
if [ "$FOREGROUND" -eq 1 ]; then
    exec "$RUN_PY" rvpc_gui.py
else
    nohup "$RUN_PY" rvpc_gui.py >/dev/null 2>&1 &
    disown 2>/dev/null || true
    exit 0
fi

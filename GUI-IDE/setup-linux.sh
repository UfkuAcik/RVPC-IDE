#!/usr/bin/env bash
set -euo pipefail

GUI_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$GUI_DIR/.venv"
VENV_PY="$VENV_DIR/bin/python"
VENV_PIO="$VENV_DIR/bin/pio"
CH32V_DIR="$HOME/.platformio/platforms/ch32v"
RULES_SRC="$GUI_DIR/linux/99-wch-link.rules"
RULES_DST="/etc/udev/rules.d/99-wch-link.rules"
ICON_SRC="$GUI_DIR/Src/rvpc_ide/assets/rvpc-ide.svg"
DESKTOP_DST="${XDG_DATA_HOME:-$HOME/.local/share}/applications/rvpc-ide.desktop"

echo "=== RVPC IDE v2.0 Linux Setup ==="

if ! command -v python3 >/dev/null 2>&1; then
    echo "[ERROR] python3 not found. Install Python 3.9+ and python3-venv first."
    exit 1
fi

# 1. Create virtual environment (PEP 668 safe on Ubuntu 24.04+, Debian 12+, Arch, etc.)
if [ ! -x "$VENV_PY" ]; then
    echo "[1/5] Creating virtual environment at $VENV_DIR..."
    if ! python3 -m venv "$VENV_DIR"; then
        echo "[ERROR] python3-venv is missing. Install it with:"
        echo "  Debian/Ubuntu: sudo apt install python3-venv python3-pip"
        exit 1
    fi
else
    echo "[1/5] Using existing virtual environment at $VENV_DIR."
fi

# 2. Install Python dependencies (includes PySide6, pyserial, PlatformIO Core)
echo "[2/5] Installing PySide6, pyserial, and PlatformIO Core..."
"$VENV_PY" -m pip install --upgrade pip --quiet
"$VENV_PY" -m pip install -r "$GUI_DIR/requirements.txt"

# 3. Pre-install CH32V PlatformIO platform
if [ ! -d "$CH32V_DIR" ]; then
    echo "[3/5] Installing CH32V003 PlatformIO platform..."
    if command -v git >/dev/null 2>&1; then
        "$VENV_PIO" pkg install -g -p "https://github.com/Community-PIO-CH32V/platform-ch32v.git" \
            || echo "  [WARN] CH32V platform pre-install failed; it will download on first Build."
    else
        "$VENV_PIO" pkg install -g -p "https://github.com/Community-PIO-CH32V/platform-ch32v/archive/refs/heads/main.zip" \
            || echo "  [WARN] CH32V platform pre-install failed; it will download on first Build."
    fi
else
    echo "[3/5] CH32V003 PlatformIO platform already installed."
fi

# 4. Install udev rules for WCH-LinkE (requires sudo)
echo "[4/5] Installing udev rules for WCH-LinkE..."
if [ -f "$RULES_SRC" ]; then
    if [ "${SKIP_UDEV:-0}" = "1" ]; then
        echo "  Skipped (SKIP_UDEV=1)."
    elif command -v sudo >/dev/null 2>&1 && sudo -n true 2>/dev/null; then
        sudo cp "$RULES_SRC" "$RULES_DST"
        sudo udevadm control --reload-rules
        sudo udevadm trigger
        echo "  Installed $RULES_DST."
    else
        echo "  To allow non-root access to WCH-LinkE, run:"
        echo "    sudo cp \"$RULES_SRC\" \"$RULES_DST\""
        echo "    sudo udevadm control --reload-rules && sudo udevadm trigger"
        echo "    sudo usermod -aG dialout,plugdev \"\$USER\""
        read -r -p "  Run sudo now to install udev rules? [y/N]: " ans || ans="n"
        if [[ "$ans" =~ ^[Yy]$ ]]; then
            sudo cp "$RULES_SRC" "$RULES_DST"
            sudo udevadm control --reload-rules
            sudo udevadm trigger
            if getent group dialout >/dev/null 2>&1; then sudo usermod -aG dialout "$USER" || true; fi
            if getent group plugdev >/dev/null 2>&1; then sudo usermod -aG plugdev "$USER" || true; fi
            echo "  Done. Re-plug your WCH-LinkE (log out/in if group membership changed)."
        fi
    fi
fi

# 5. Install desktop launcher & optional minichlink build
echo "[5/5] Installing desktop entry..."
chmod +x "$GUI_DIR/run-ide.sh"
mkdir -p "$(dirname "$DESKTOP_DST")"
cat > "$DESKTOP_DST" <<EOF
[Desktop Entry]
Type=Application
Name=RVPC IDE
Comment=Olimex RVPC (CH32V003) Development Environment
Exec="$GUI_DIR/run-ide.sh"
Icon=$ICON_SRC
Terminal=false
Categories=Development;IDE;Electronics;
StartupNotify=true
EOF
echo "  Created $DESKTOP_DST."

if [ ! -x "$GUI_DIR/Src/tools/minichlink/minichlink" ] && command -v gcc >/dev/null 2>&1; then
    if pkg-config --exists libusb-1.0 2>/dev/null; then
        echo "[Optional] Building native Linux minichlink binary..."
        make -C "$GUI_DIR/Src/tools/minichlink" minichlink || echo "  (Skipped: minichlink build failed; wlink still works.)"
    fi
fi

echo ""
echo "Setup complete! Launch RVPC IDE with:"
echo "  $GUI_DIR/run-ide.sh"

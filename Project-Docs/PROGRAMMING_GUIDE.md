# RVPC Programming Guide (WCH-LinkE & RVPC IDE v2.0)

This guide explains how to wire, configure, write, build, and flash firmware for the **Olimex RVPC (CH32V003)** retro-computer using **RVPC IDE v2.0** on **Windows** and **Linux**.

---

## 1. Hardware Preparation & Wiring

You will need the **Olimex RVPC board** and a **WCH-LinkE** programmer/debugger.

### Pin Connections

| WCH-LinkE | Olimex RVPC | Notes |
|---|---|---|
| `SWDIO` | `PGM` (`PD1`) | Single-wire debug/programming line (SDI) |
| `GND` | `GND` | Common ground reference (required) |
| `5V` *(optional)* | `PWR_JACK1` (`5V DC`) | **Only** if no external 5V barrel adapter is connected |

```text
[PC USB Port 1] ---> (USB to 5V Barrel Adapter) ---> [ Olimex RVPC (CH32V003) ]
                                                        |         |
                                                      (GND)   (PGM / PD1)
                                                        |         |
[PC USB Port 2] ---> (USB Cable) ------------------> [ WCH-LinkE ]
```

> **Important Warnings**
> - **Unplug your PS/2 keyboard** while programming — the `PGM` (`PD1`) pin is shared with the keyboard interface.
> - **Do not double-power the board** — use either the 5V DC barrel adapter *or* the WCH-LinkE `5V` pin, not both at the same time.

---

## 2. WCH-LinkE Mode & Driver Setup

The WCH-LinkE supports two USB modes. **RVPC IDE requires RISC-V mode (`1A86:8010`).**

| Mode | USB VID:PID | Blue LED (Idle) | Compatible with CH32V003? |
|---|---|---|---|
| **RISC-V (`WCH-LinkRV`)** | `1A86:8010` | Off (blinks on activity) | ✅ **Yes** |
| **ARM (`WCH CMSIS-DAP`)** | `1A86:8012` | Solid On | ❌ No |

### Windows Setup
1. **Launch `GUI-IDE/Run-IDE.bat`** — on first run, it automatically creates `GUI-IDE\.venv` and installs `PySide6`, `pyserial`, `PlatformIO`, and the `CH32V` platform. Subsequent runs launch silently via `pythonw.exe` with no console window.
2. **Switch to RISC-V mode** (if your probe is in ARM mode `1A86:8012`):
   - **Option A (Hardware):** Unplug the WCH-LinkE, hold down the **`ModeS`** button, plug it back into USB, then release the button.
   - **Option B (Software — no case opening):** Install WinUSB on `WCH CMSIS-DAP (Interface 0)` using Zadig, open RVPC IDE's **Hardware** tab, and click **Switch ARM → RISC-V** *(or use WCH-LinkUtility)*.
3. **Bind WinUSB Driver** (required for `wlink` and `minichlink`):
   - Download and open [Zadig](https://zadig.akeo.ie/).
   - Enable **`Options → List All Devices`**.
   - Select **`WCH-Link (Interface 0)`** (`1A86 8010`). *Do not modify Interface 1 (`COMxx` serial port).*
   - Choose **`WinUSB`** as the target driver and click **Install Driver / Replace Driver**.

### Linux Setup
Run the included setup script once — it creates a PEP 668-safe `.venv`, installs `PySide6`, `pyserial`, and `platformio`, installs udev rules (`GUI-IDE/linux/99-wch-link.rules`), adds a desktop launcher, and builds `minichlink` if `gcc` and `libusb-1.0` headers are present:
```bash
chmod +x GUI-IDE/setup-linux.sh GUI-IDE/run-ide.sh
./GUI-IDE/setup-linux.sh
```
For manual udev installation:
```bash
sudo cp GUI-IDE/linux/99-wch-link.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules && sudo udevadm trigger
sudo usermod -aG dialout,plugdev "$USER"
```
*(Re-plug your WCH-LinkE after applying the rule.)*

---

## 3. Using RVPC IDE v2.0

### Launching the IDE
- **Windows:** Double-click **`GUI-IDE/Run-IDE.bat`** — launches silently via `pythonw.exe` with no lingering terminal window.
- **Linux:** Run **`./GUI-IDE/run-ide.sh`** *(detaches from the terminal; pass `--foreground` to view stdout)*.

### Multi-Project Explorer
- Each PlatformIO project sits cleanly in its own **top-level root node** (`PROJECTS (N)`).
- Use the Explorer toolbar or **`File`** menu to:
  - **New RVPC Project (`Ctrl+Shift+N`)**: Creates a new project from built-in templates (`Blank CH32V003`, `GPIO / LED Blink`, `Buzzer Melody`, `VGA Signal Timing Starter`) **outside** any existing project folder to prevent nested-project clutter.
  - **Add Project / Folder**: Adds an additional project without closing currently open ones.
  - **Close Project / Close Open Files in Project / Close File**: Right-click any project, folder, or open file (marked `●`) to close it cleanly without deleting files on disk.

### Editing, Building & Flashing
1. Double-click any file (e.g., `src/main.c`) to open it in a tab.
   - Use the **`×`** button on any tab, the **`×`** button in the breadcrumb bar, or **`Ctrl+W`** to close files.
   - Unsaved changes show a `●` indicator and prompt before closing.
2. Select your active **Project**, **Env**, and **Upload** protocol in the top toolbar:
   - **`wlink` (Recommended):** Fast, reliable flashing on both Windows and Linux with clean exit (works even for official Olimex demos whose `platformio.ini` lacks `upload_protocol`).
   - **`minichlink`:** Classic `ch32v003fun` programmer with automatic exit watchdog.
   - **`PIO default`:** Delegates directly to `pio run --target upload`.
3. Check connection via the top-right **status pill** or the **Hardware** sidebar tab (displays probe firmware, chip ID, flash size, UID, read protection, ISA, and UART COM port).
4. Click **Build (`F7`)** to compile or **Flash (`F5`)** to verify connection, compile, and upload. Click **Stop (`Shift+F5`)** to cancel any running task.
5. Watch compiler diagnostics in the **Build Output** and **Problems** tabs (click any error/warning to jump straight to that line) and check CH32V003 **RAM (2 KB)** / **Flash (16 KB)** progress bars in the **Hardware** tab and status bar.

### Hardware Controls & Debugging
- **Chip Actions (`Hardware` tab / `Hardware` menu):** `Erase Flash` *(instantly silences running firmware/buzzer)*, `Reset`, `Halt`, `Resume`, `Unprotect Flash`.
- **Serial Monitor:** Connects to the WCH-Link USB serial port (`COMxx` / `/dev/ttyACMx`) with selectable baud rate, timestamps, auto-scroll, and automatic suspend/resume while flashing.
- **SDI Debug:** Streams single-wire `printf` output via `wlink sdi-print` or `minichlink -T`.
- **Themes:** Click the **theme button** on the top right (or **`View → Theme`**) to choose from **9 themes**, including **Dark+**, **Light**, **Matrix Rain (Animated)** *(with pause/resume toggle)*, **Cyberpunk Neon**, **Amber Retro CRT**, **Dracula**, **Nord Frost**, **Monokai Pro**, and **Oceanic Teal**.

---

## 4. Writing CH32V003 Firmware (`noneos-sdk`)

### Olimex RVPC Pinout Summary

| Function | CH32V003 Pin | Notes |
|---|---|---|
| Programming / SDI (`PGM`) | `PD1` | Shared with PS/2 keyboard — unplug keyboard when flashing |
| Piezo Buzzer | `PC4` | Push-pull output (`GPIO_Mode_Out_PP`) |
| VGA Data | `PC2` | SPI/timer video output |
| VGA HSYNC | `PC1` | Horizontal sync |
| VGA VSYNC | `PA1` | Vertical sync (requires `RCC_HSEConfig(RCC_HSE_OFF)` & `GPIO_Remap_PA1_2` disabled) |
| PS/2 Clock / Data | `PD1` / `PC0` *(check schematic)* | See `Olimex-Docs/RVPC_Rev_B.pdf` |

### Basic WCH SDK Helpers
- `Delay_Ms(100);` — Delay for 100 milliseconds *(call `Delay_Init();` first)*.
- `Delay_Us(500);` — Delay for 500 microseconds.
- `GPIO_WriteBit(GPIOC, GPIO_Pin_4, Bit_SET);` — Drive `PC4` high (Buzzer ON).
- `GPIO_WriteBit(GPIOC, GPIO_Pin_4, Bit_RESET);` — Drive `PC4` low (Buzzer OFF).

---

## 5. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `ARM Mode (1A86:8012)` | Probe is in CMSIS-DAP mode | Use **Switch ARM → RISC-V** in the **Hardware** tab, or hold **`ModeS`** while re-plugging USB. |
| `WinUSB Driver Missing` (Code 28) | Windows has no driver for `1A86:8010` Interface 0 | Use **Zadig** → `Options → List All Devices` → `WCH-Link (Interface 0)` → install **`WinUSB`**. |
| `USB Permission Denied` (Linux) | Missing udev rule | Run `./GUI-IDE/setup-linux.sh` or copy `GUI-IDE/linux/99-wch-link.rules` to `/etc/udev/rules.d/` and re-plug. |
| `No Target Chip` | Probe OK, CH32V003 not responding | Verify `SWDIO → PGM`, `GND → GND`, 5V power, and **unplug any PS/2 keyboard**. |
| Upload crashes with OpenOCD (`-1073741819`) | `platformio.ini` defaults to `wch-link` (OpenOCD) on WinUSB | Switch **Upload** protocol dropdown in the toolbar to **`wlink`**. |
| Buzzer won't stop beeping | Test firmware running in flash | Click **Erase** in the toolbar (or **Hardware → Erase Flash**). |

Happy hacking!

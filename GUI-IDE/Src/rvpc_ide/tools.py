"""Tool discovery, PlatformIO parsing, USB/WCH-LinkE probing, and ARM->RISC-V mode switch."""

from __future__ import annotations

import configparser
import ctypes
import ctypes.util
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple


_NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
_SRC_DIR = Path(__file__).resolve().parent.parent


@dataclass
class ToolPaths:
    pio_cmd: List[str]
    pio_available: bool
    wlink_exe: Optional[str]
    minichlink_exe: Optional[str]
    libusb_dll: Optional[str]


def resolve_tools() -> ToolPaths:
    home = Path.home()
    pio_pkgs = home / ".platformio" / "packages"
    exe_ext = ".exe" if os.name == "nt" else ""
    py_bin_dir = Path(sys.executable).resolve().parent

    # Prefer PlatformIO installed inside the active Python/.venv environment first
    pio_bin = None
    for cand in (py_bin_dir / f"pio{exe_ext}", py_bin_dir / f"platformio{exe_ext}"):
        if cand.is_file() and (os.name == "nt" or os.access(cand, os.X_OK)):
            pio_bin = str(cand)
            break
    if not pio_bin:
        pio_bin = shutil.which("pio") or shutil.which("platformio")
    if not pio_bin and os.name != "nt":
        for cand in (
            home / ".local" / "bin" / "pio",
            home / ".platformio" / "penv" / "bin" / "pio",
        ):
            if cand.is_file() and os.access(cand, os.X_OK):
                pio_bin = str(cand)
                break
    if pio_bin:
        pio_cmd = [pio_bin]
        pio_available = True
    else:
        # Check if platformio Python module is importable
        try:
            __import__("platformio")
            pio_cmd = [sys.executable, "-m", "platformio"]
            pio_available = True
        except Exception:
            pio_cmd = [sys.executable, "-m", "platformio"]
            pio_available = False

    wlink_candidates = [
        pio_pkgs / "tool-wlink" / f"wlink{exe_ext}",
        home / ".cargo" / "bin" / f"wlink{exe_ext}",
        _SRC_DIR / "tools" / "wlink" / f"wlink{exe_ext}",
    ]
    wlink_exe = shutil.which("wlink")
    if not wlink_exe:
        for cand in wlink_candidates:
            if cand.is_file() and (os.name == "nt" or os.access(cand, os.X_OK)):
                wlink_exe = str(cand)
                break

    minichlink_candidates = [
        _SRC_DIR / "tools" / "minichlink" / f"minichlink{exe_ext}",
        pio_pkgs / "tool-minichlink" / f"minichlink{exe_ext}",
    ]
    minichlink_exe = None
    for cand in minichlink_candidates:
        if cand.is_file() and (os.name == "nt" or os.access(cand, os.X_OK)):
            minichlink_exe = str(cand)
            break
    if not minichlink_exe:
        minichlink_exe = shutil.which("minichlink")

    libusb_dll: Optional[str] = None
    if os.name == "nt":
        dll_cand = _SRC_DIR / "tools" / "minichlink" / "libusb-1.0.dll"
        if dll_cand.is_file():
            libusb_dll = str(dll_cand)
    else:
        found = ctypes.util.find_library("usb-1.0")
        if found:
            libusb_dll = found
        else:
            for cand in (
                "/usr/lib/x86_64-linux-gnu/libusb-1.0.so.0",
                "/usr/lib/aarch64-linux-gnu/libusb-1.0.so.0",
                "/usr/lib/libusb-1.0.so.0",
                "/usr/local/lib/libusb-1.0.so.0",
            ):
                if os.path.isfile(cand):
                    libusb_dll = cand
                    break

    return ToolPaths(
        pio_cmd=pio_cmd,
        pio_available=pio_available,
        wlink_exe=wlink_exe,
        minichlink_exe=minichlink_exe,
        libusb_dll=libusb_dll,
    )


def find_project_root(path: str) -> Optional[str]:
    if not path:
        return None
    cur = Path(path).resolve()
    if cur.is_file():
        cur = cur.parent
    for parent in [cur, *cur.parents]:
        if (parent / "platformio.ini").is_file():
            return str(parent)
    return None


def discover_projects(workspace_dir: str, max_depth: int = 3) -> List[str]:
    """Find all PlatformIO projects inside workspace_dir up to max_depth."""
    if not workspace_dir or not os.path.isdir(workspace_dir):
        return []
    root = Path(workspace_dir)
    skip_dirs = {".git", ".pio", "__pycache__", ".vscode", "node_modules"}
    found: List[str] = []

    def _walk(cur: Path, depth: int) -> None:
        if (cur / "platformio.ini").is_file():
            found.append(str(cur))
            return  # Don't recurse inside an already discovered project
        if depth >= max_depth:
            return
        try:
            entries = sorted(cur.iterdir(), key=lambda e: e.name.lower())
        except OSError:
            return
        for entry in entries:
            if entry.is_dir() and entry.name not in skip_dirs and not entry.name.startswith("."):
                _walk(entry, depth + 1)

    _walk(root, 0)
    return found


@dataclass
class PioProjectInfo:
    project_dir: str
    envs: List[str] = field(default_factory=list)
    default_env: str = ""
    upload_protocols: Dict[str, str] = field(default_factory=dict)


def parse_platformio_envs(project_dir: str) -> PioProjectInfo:
    info = PioProjectInfo(project_dir=project_dir)
    ini_path = Path(project_dir) / "platformio.ini"
    if not ini_path.is_file():
        return info

    cp = configparser.ConfigParser(
        interpolation=None,
        inline_comment_prefixes=(";", "#"),
    )
    try:
        cp.read(ini_path, encoding="utf-8")
    except Exception:
        return info

    if cp.has_section("platformio") and cp.has_option("platformio", "default_envs"):
        raw_def = cp.get("platformio", "default_envs").strip()
        if raw_def:
            info.default_env = raw_def.split(",")[0].strip()

    for section in cp.sections():
        if section.startswith("env:"):
            env_name = section[4:].strip()
            if env_name:
                info.envs.append(env_name)
                if cp.has_option(section, "upload_protocol"):
                    info.upload_protocols[env_name] = cp.get(section, "upload_protocol").strip()

    if not info.default_env and info.envs:
        info.default_env = info.envs[0]
    return info


@dataclass
class UsbProbeState:
    has_rv_device: bool = False       # 1A86:8010 present
    has_arm_device: bool = False      # 1A86:8012 present
    rv_mi00_ok: bool = False          # WinUSB/driver or Linux rw permission OK
    rv_mi00_problem: int = -1         # Windows ProblemCode (28 = missing driver)
    arm_mi00_ok: bool = False
    permission_denied: bool = False   # Linux udev permission missing
    com_port: str = ""                # e.g. COM11 or /dev/ttyACM0


def probe_usb_windows() -> UsbProbeState:
    state = UsbProbeState()
    if os.name != "nt":
        return state
    ps_script = (
        "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; "
        "$devs = Get-PnpDevice -PresentOnly | Where-Object { $_.InstanceId -match 'VID_1A86&PID_801[02]' }; "
        "$out = foreach ($d in $devs) { "
        "$pc = (Get-PnpDeviceProperty -InstanceId $d.InstanceId -KeyName 'DEVPKEY_Device_ProblemCode' -ErrorAction SilentlyContinue).Data; "
        "[PSCustomObject]@{ Id=$d.InstanceId; Status=[string]$d.Status; Name=[string]$d.FriendlyName; Problem=$pc } "
        "}; "
        "@($out) | ConvertTo-Json -Compress"
    )
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_script],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=6,
            creationflags=_NO_WINDOW,
        )
        raw = res.stdout.strip()
        if not raw:
            return state
        items = json.loads(raw)
        if isinstance(items, dict):
            items = [items]
        for item in items:
            inst = (item.get("Id") or "").upper()
            status = item.get("Status") or ""
            name = item.get("Name") or ""
            problem = item.get("Problem")
            problem_code = int(problem) if problem is not None else -1

            if "PID_8010" in inst:
                state.has_rv_device = True
                if "MI_00" in inst:
                    state.rv_mi00_ok = (status == "OK" and problem_code in (0, -1))
                    state.rv_mi00_problem = problem_code
                elif "MI_01" in inst:
                    m = re.search(r"(COM\d+)", name)
                    if m:
                        state.com_port = m.group(1)
            elif "PID_8012" in inst:
                state.has_arm_device = True
                if "MI_00" in inst:
                    state.arm_mi00_ok = (status == "OK" and problem_code in (0, -1))
                elif "MI_01" in inst and not state.com_port:
                    m = re.search(r"(COM\d+)", name)
                    if m:
                        state.com_port = m.group(1)
    except Exception:
        pass
    return state


def probe_usb_linux(sysfs_root: str = "/sys/bus/usb/devices", dev_root: str = "/dev/bus/usb") -> UsbProbeState:
    """Inspect Linux sysfs USB entries for WCH-LinkE (1a86:8010 / 8012) and check udev permissions."""
    state = UsbProbeState()
    root = Path(sysfs_root)
    if not root.is_dir():
        return state

    try:
        entries = list(root.iterdir())
    except OSError:
        return state

    for entry in entries:
        vid_file = entry / "idVendor"
        pid_file = entry / "idProduct"
        if not (vid_file.is_file() and pid_file.is_file()):
            continue
        try:
            vid = vid_file.read_text(encoding="utf-8", errors="ignore").strip().lower()
            pid = pid_file.read_text(encoding="utf-8", errors="ignore").strip().lower()
        except OSError:
            continue
        if vid != "1a86" or pid not in ("8010", "8012"):
            continue

        rw_ok = True
        bus_file = entry / "busnum"
        dev_file = entry / "devnum"
        if bus_file.is_file() and dev_file.is_file():
            try:
                busnum = int(bus_file.read_text(encoding="utf-8").strip())
                devnum = int(dev_file.read_text(encoding="utf-8").strip())
                dev_node = os.path.join(dev_root, f"{busnum:03d}", f"{devnum:03d}")
                if os.path.exists(dev_node):
                    rw_ok = os.access(dev_node, os.R_OK | os.W_OK)
            except (OSError, ValueError):
                rw_ok = True

        if pid == "8010":
            state.has_rv_device = True
            state.rv_mi00_ok = rw_ok
            if not rw_ok:
                state.permission_denied = True
        elif pid == "8012":
            state.has_arm_device = True
            state.arm_mi00_ok = rw_ok
            if not rw_ok:
                state.permission_denied = True

    if sysfs_root == "/sys/bus/usb/devices":
        for dev, _label, is_wch in list_serial_ports():
            if is_wch:
                state.com_port = dev
                break

    return state


def probe_usb() -> UsbProbeState:
    if os.name == "nt":
        return probe_usb_windows()
    if sys.platform.startswith("linux"):
        return probe_usb_linux()
    return UsbProbeState()


def switch_arm_to_riscv(tools: ToolPaths) -> Tuple[bool, str]:
    """Switch a WCH-LinkE from ARM/DAP mode (1A86:8012) to RISC-V mode (1A86:8010)."""
    if tools.libusb_dll and (os.path.isfile(tools.libusb_dll) or os.name != "nt"):
        try:
            if os.name == "nt" and hasattr(os, "add_dll_directory"):
                os.add_dll_directory(os.path.dirname(tools.libusb_dll))
            lib = ctypes.CDLL(tools.libusb_dll)

            lib.libusb_init.argtypes = [ctypes.POINTER(ctypes.c_void_p)]
            lib.libusb_init.restype = ctypes.c_int
            lib.libusb_open_device_with_vid_pid.argtypes = [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint16]
            lib.libusb_open_device_with_vid_pid.restype = ctypes.c_void_p
            lib.libusb_claim_interface.argtypes = [ctypes.c_void_p, ctypes.c_int]
            lib.libusb_claim_interface.restype = ctypes.c_int
            lib.libusb_bulk_transfer.argtypes = [
                ctypes.c_void_p,
                ctypes.c_ubyte,
                ctypes.c_char_p,
                ctypes.c_int,
                ctypes.POINTER(ctypes.c_int),
                ctypes.c_uint,
            ]
            lib.libusb_bulk_transfer.restype = ctypes.c_int
            lib.libusb_release_interface.argtypes = [ctypes.c_void_p, ctypes.c_int]
            lib.libusb_close.argtypes = [ctypes.c_void_p]
            lib.libusb_exit.argtypes = [ctypes.c_void_p]

            ctx = ctypes.c_void_p()
            if lib.libusb_init(ctypes.byref(ctx)) != 0:
                return False, "libusb_init failed."
            try:
                if lib.libusb_open_device_with_vid_pid(ctx, 0x1A86, 0x8010):
                    return True, "WCH-LinkE is already in RISC-V mode (1A86:8010)."
                dev = lib.libusb_open_device_with_vid_pid(ctx, 0x1A86, 0x8012)
                if not dev:
                    hint = (
                        "Install WinUSB on 'WCH CMSIS-DAP (Interface 0)' using Zadig first, "
                        if os.name == "nt"
                        else "Install udev rules (./GUI-IDE/setup-linux.sh) first, "
                    )
                    return (
                        False,
                        f"Could not open 1A86:8012. {hint}or hold the ModeS button while re-plugging USB.",
                    )
                try:
                    rc = lib.libusb_claim_interface(dev, 0)
                    if rc != 0:
                        return False, f"Failed to claim USB interface 0 (code {rc})."
                    cmd = b"\x81\xff\x01\x52"
                    transferred = ctypes.c_int(0)
                    rc = lib.libusb_bulk_transfer(dev, 0x02, cmd, len(cmd), ctypes.byref(transferred), 2000)
                    if rc == 0 and transferred.value == len(cmd):
                        return True, "Switched WCH-LinkE to RISC-V mode (1A86:8010)."
                    return False, f"USB bulk transfer failed (rc={rc})."
                finally:
                    lib.libusb_release_interface(dev, 0)
                    lib.libusb_close(dev)
            finally:
                lib.libusb_exit(ctx)
        except Exception as exc:
            return False, f"Mode switch error: {exc}"

    if tools.wlink_exe:
        try:
            res = subprocess.run(
                [tools.wlink_exe, "mode-switch", "--rv"],
                capture_output=True,
                text=True,
                timeout=6,
                creationflags=_NO_WINDOW,
            )
            out = (res.stdout + res.stderr).strip()
            if res.returncode == 0:
                return True, out or "Switched to RISC-V mode."
            return False, out or "wlink mode-switch failed."
        except Exception as exc:
            return False, str(exc)

    return False, "Neither libusb-1.0.dll nor wlink was found."


@dataclass
class HardwareStatus:
    state: str = "NO_PROBE"  # CONNECTED, ARM_MODE, DRIVER_MISSING, NO_TARGET, NO_PROBE
    summary: str = "Disconnected"
    detail: str = ""
    probe_name: str = ""
    probe_version: str = ""
    chip_name: str = ""
    chip_id: str = ""
    flash_size: str = ""
    uid: str = ""
    read_protected: str = ""
    isa: str = ""
    com_port: str = ""
    backend: str = ""


def _parse_wlink_status(output: str, status: HardwareStatus) -> None:
    m = re.search(r"Connected to\s+([^\r\n]+)", output)
    if m:
        line = m.group(1).strip()
        status.probe_name = line
        mv = re.search(r"(v[\d.]+(?:\(v\d+\))?)", line)
        if mv:
            status.probe_version = mv.group(1)

    m = re.search(r"Attached chip:\s*([^\r\n]+?)(?:\s*\(ChipID:\s*(0x[0-9a-fA-F]+)\))?$", output, re.M)
    if m:
        status.chip_name = m.group(1).strip()
        if m.group(2):
            status.chip_id = m.group(2)

    m = re.search(r"FlashSize\(([^)]+)\)", output)
    if m:
        status.flash_size = m.group(1)

    m = re.search(r"UID\(([^)]+)\)", output)
    if m:
        status.uid = m.group(1)

    m = re.search(r"Flash protected:\s*(\w+)", output, re.I)
    if m:
        status.read_protected = "Protected" if m.group(1).lower() == "true" else "Disabled"

    m = re.search(r"RISC-V ISA\(misa\):\s*Some\(\"([^\"]+)\"\)", output)
    if m:
        status.isa = m.group(1)


def _parse_minichlink_status(output: str, status: HardwareStatus) -> None:
    m = re.search(r"WCH Programmer is\s+([^\r\n]+)", output)
    if m:
        status.probe_name = f"WCH-{m.group(1).strip()}"
    m = re.search(r"Chip Type:\s*([^\r\n]+)", output)
    if m:
        ct = m.group(1).strip()
        status.chip_name = f"CH32V{ct}" if ct.isdigit() else ct
    m = re.search(r"Flash Storage:\s*([^\r\n]+)", output)
    if m:
        status.flash_size = m.group(1).strip()
    m = re.search(r"Part UUID\s*:\s*([^\r\n]+)", output)
    if m:
        status.uid = m.group(1).strip()
    m = re.search(r"Part Type.*:\s*([^\r\n]+)", output)
    if m:
        status.chip_id = m.group(1).strip()
    m = re.search(r"Read protection:\s*([^\r\n]+)", output)
    if m:
        status.read_protected = m.group(1).strip().capitalize()


def probe_hardware(tools: ToolPaths) -> HardwareStatus:
    """Probe WCH-LinkE and attached CH32V003 with timeouts and actionable Windows/Linux diagnostics."""
    usb = probe_usb()
    status = HardwareStatus(com_port=usb.com_port)

    # Try wlink first (fast, reliable clean exit on Windows).
    if tools.wlink_exe:
        try:
            res = subprocess.run(
                [tools.wlink_exe, "status"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=6,
                creationflags=_NO_WINDOW,
            )
            out = res.stdout + "\n" + res.stderr
            if res.returncode == 0 and ("Attached chip:" in out or "Connected to" in out):
                status.backend = "wlink"
                _parse_wlink_status(out, status)
                if status.chip_name:
                    status.state = "CONNECTED"
                    status.summary = f"{status.chip_name} Connected"
                    status.detail = status.probe_name
                    return status
            if "Connected to" in out and "Attached chip:" not in out:
                status.backend = "wlink"
                _parse_wlink_status(out, status)
                status.state = "NO_TARGET"
                status.summary = "No Target Chip"
                status.detail = (
                    "WCH-LinkE detected in RISC-V mode, but CH32V003 did not respond. "
                    "Check SWDIO->PGM, GND, 5V power, and unplug any PS/2 keyboard."
                )
                return status
        except subprocess.TimeoutExpired:
            status.detail = "wlink status timed out."
        except Exception as exc:
            status.detail = str(exc)

    # Fallback to minichlink if wlink didn't succeed.
    if tools.minichlink_exe:
        try:
            res = subprocess.run(
                [tools.minichlink_exe],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
                creationflags=_NO_WINDOW,
            )
            out = res.stdout + "\n" + res.stderr
            if "Setup success" in out and "Error:" not in out:
                status.backend = "minichlink"
                _parse_minichlink_status(out, status)
                status.state = "CONNECTED"
                status.summary = f"{status.chip_name or 'CH32V003'} Connected"
                status.detail = status.probe_name
                return status
        except subprocess.TimeoutExpired:
            status.detail = "minichlink timed out."
        except Exception as exc:
            status.detail = str(exc)

    # Diagnose failure using USB state (Windows PnP / Linux sysfs).
    if usb.permission_denied:
        status.state = "PERMISSION_DENIED"
        status.summary = "USB Permission Denied"
        status.detail = (
            "WCH-LinkE was detected, but your Linux user lacks read/write access to the USB device. "
            "Run ./GUI-IDE/setup-linux.sh (or install GUI-IDE/linux/99-wch-link.rules into /etc/udev/rules.d/) "
            "and re-plug the probe."
        )
        return status

    if usb.has_arm_device and not usb.has_rv_device:
        status.state = "ARM_MODE"
        status.summary = "ARM Mode (1A86:8012)"
        status.detail = (
            "WCH-LinkE is in ARM / CMSIS-DAP mode instead of RISC-V mode (1A86:8010). "
            "Use 'Switch ARM -> RISC-V' or hold ModeS while plugging in USB."
        )
        return status

    if usb.has_rv_device and not usb.rv_mi00_ok and usb.rv_mi00_problem == 28:
        status.state = "DRIVER_MISSING"
        status.summary = "WinUSB Driver Missing"
        status.detail = (
            "WCH-LinkE is in RISC-V mode (1A86:8010), but Interface 0 has no driver (Code 28). "
            "Open Zadig -> Options -> List All Devices -> WCH-Link (Interface 0) -> Install WinUSB."
        )
        return status

    if usb.has_rv_device and usb.rv_mi00_ok:
        status.state = "NO_TARGET"
        status.summary = "No Target Chip"
        status.detail = (
            "WCH-LinkE (1A86:8010) is ready, but CH32V003 did not respond. "
            "Check SWDIO->PGM, GND, 5V power, and unplug any PS/2 keyboard."
        )
        return status

    status.state = "NO_PROBE"
    status.summary = "Device Not Found"
    status.detail = "Connect your WCH-LinkE programmer via USB."
    return status


def list_serial_ports() -> List[Tuple[str, str, bool]]:
    """Return list of (device, label, is_wch_link)."""
    result: List[Tuple[str, str, bool]] = []
    try:
        from serial.tools import list_ports

        for p in sorted(list_ports.comports(), key=lambda x: x.device):
            is_wch = (p.vid == 0x1A86 and p.pid in (0x8010, 0x8012))
            desc = p.description or "Serial Port"
            tag = " [WCH-Link]" if is_wch else ""
            result.append((p.device, f"{p.device} - {desc}{tag}", is_wch))
    except Exception:
        pass
    return result

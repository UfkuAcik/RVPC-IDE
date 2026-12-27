"""Entry point for the RVPC IDE (PySide6 / Qt6)."""

import os
import sys

# Ensure the local rvpc_ide package is importable regardless of cwd.
_SRC_DIR = os.path.dirname(os.path.abspath(__file__))
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

# Ensure the active Python / .venv scripts folder and bundled minichlink are on PATH
# so subprocess calls (PlatformIO, minichlink) work cleanly on fresh installations.
_extra_paths = [
    os.path.dirname(os.path.abspath(sys.executable)),
    os.path.join(_SRC_DIR, "tools", "minichlink"),
]
_cur_path = os.environ.get("PATH", "")
for _p in reversed(_extra_paths):
    if os.path.isdir(_p) and _p not in _cur_path.split(os.pathsep):
        _cur_path = _p + (os.pathsep + _cur_path if _cur_path else "")
os.environ["PATH"] = _cur_path

from rvpc_ide.main_window import main


if __name__ == "__main__":
    raise SystemExit(main())

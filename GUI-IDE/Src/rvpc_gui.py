"""Entry point for the RVPC IDE (PySide6 / Qt6)."""

import os
import sys

# Ensure the local rvpc_ide package is importable regardless of cwd.
_SRC_DIR = os.path.dirname(os.path.abspath(__file__))
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from rvpc_ide.main_window import main


if __name__ == "__main__":
    raise SystemExit(main())

#!/bin/bash
echo "Starting RVPC IDE..."
cd "$(dirname "$0")/Src"
python3 rvpc_gui.py
if [ $? -ne 0 ]; then
    echo ""
    echo "[ERROR] Python 3 is not installed or not in PATH."
    echo "Please install python3 and tkinter, then try again."
    read -p "Press any key to continue..."
fi

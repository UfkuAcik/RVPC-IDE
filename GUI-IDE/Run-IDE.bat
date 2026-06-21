@echo off
TITLE RVPC IDE
echo Starting RVPC IDE...
cd Src
python rvpc_gui.py
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Python is not installed or not added to PATH.
    echo Please install Python from python.org and try again.
    pause
)

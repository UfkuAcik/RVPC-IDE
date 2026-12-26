@echo off
setlocal
set "ROOT=%~dp0"
set "APP=%ROOT%Src\rvpc_gui.py"

where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python 3 is not installed or not added to PATH.
    echo Please install Python from https://www.python.org and try again.
    pause
    exit /b 1
)

python -c "import PySide6, serial" >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Required Python packages are missing ^(PySide6, pyserial^).
    echo Run: pip install -r "%ROOT%requirements.txt"
    pause
    exit /b 1
)

where pythonw >nul 2>&1
if %errorlevel% equ 0 (
    start "" pythonw "%APP%"
) else (
    start "" /b python "%APP%"
)
exit /b 0

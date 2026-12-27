@echo off
setlocal EnableDelayedExpansion
set "ROOT=%~dp0"
set "APP=%ROOT%Src\rvpc_gui.py"
set "VENV=%ROOT%.venv"
set "VENV_PY=%VENV%\Scripts\python.exe"
set "VENV_PYW=%VENV%\Scripts\pythonw.exe"
set "VENV_PIO=%VENV%\Scripts\pio.exe"
set "CH32V_DIR=%USERPROFILE%\.platformio\platforms\ch32v"

:: Fast path 1: dedicated .venv already has all dependencies
if exist "%VENV_PY%" (
    "%VENV_PY%" -c "import PySide6, serial, platformio" >nul 2>&1
    if !errorlevel! equ 0 (
        set "RUN_PYW=%VENV_PYW%"
        set "RUN_PY=%VENV_PY%"
        goto launch
    )
)

:: Locate Python 3.9+ (PATH first, then Windows py launcher)
set "SYS_PY="
set "SYS_PYW="
where python >nul 2>&1
if !errorlevel! equ 0 (
    python -c "import sys; raise SystemExit(0 if sys.version_info >= (3,9) else 1)" >nul 2>&1
    if !errorlevel! equ 0 (
        set "SYS_PY=python"
        where pythonw >nul 2>&1
        if !errorlevel! equ 0 set "SYS_PYW=pythonw"
    )
)
if not defined SYS_PY (
    where py >nul 2>&1
    if !errorlevel! equ 0 (
        py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3,9) else 1)" >nul 2>&1
        if !errorlevel! equ 0 (
            set "SYS_PY=py -3"
            where pyw >nul 2>&1
            if !errorlevel! equ 0 set "SYS_PYW=pyw -3"
        )
    )
)
if not defined SYS_PY (
    echo [ERROR] Python 3.9 or newer was not found on this computer.
    echo Please install Python from https://www.python.org/downloads/
    echo ^(Check "Add python.exe to PATH" during installation.^)
    echo.
    pause
    exit /b 1
)

:: Fast path 2: system Python already has all dependencies (avoids redundant 150 MB download)
%SYS_PY% -c "import PySide6, serial, platformio" >nul 2>&1
if !errorlevel! equ 0 (
    set "RUN_PYW=%SYS_PYW%"
    set "RUN_PY=%SYS_PY%"
    goto launch
)

:: First-run automatic setup into isolated .venv
echo ============================================================================
echo   RVPC IDE v2.0 - First-Time Automatic Setup
echo   Installing PySide6, pyserial, PlatformIO and CH32V toolchain...
echo   (This only happens once and takes about 1-2 minutes.)
echo ============================================================================
echo.

if not exist "%VENV_PY%" (
    echo [1/3] Creating isolated virtual environment ^(.venv^)...
    %SYS_PY% -m venv "%VENV%"
    if !errorlevel! neq 0 (
        echo [ERROR] Failed to create virtual environment at "%VENV%".
        pause
        exit /b 1
    )
) else (
    echo [1/3] Using existing virtual environment ^(.venv^).
)

echo [2/3] Installing PySide6, pyserial and PlatformIO...
"%VENV_PY%" -m pip install --upgrade pip --quiet
"%VENV_PY%" -m pip install -r "%ROOT%requirements.txt"
if !errorlevel! neq 0 (
    echo.
    echo [ERROR] Failed to install Python packages from requirements.txt.
    echo - Check your internet connection and firewall/proxy settings.
    echo - If you are behind a corporate SSL proxy, configure SSL_CERT_FILE
    echo   or install manually using your trusted CA certificate bundle.
    echo.
    pause
    exit /b 1
)

if not exist "%CH32V_DIR%" (
    echo [3/3] Installing CH32V003 PlatformIO platform...
    where git >nul 2>&1
    if !errorlevel! equ 0 (
        "%VENV_PIO%" pkg install -g -p "https://github.com/Community-PIO-CH32V/platform-ch32v.git"
    ) else (
        "%VENV_PIO%" pkg install -g -p "https://github.com/Community-PIO-CH32V/platform-ch32v/archive/refs/heads/main.zip"
    )
    if !errorlevel! neq 0 (
        echo [WARN] Could not pre-install CH32V platform. It will download on first Build.
    )
) else (
    echo [3/3] CH32V003 PlatformIO platform already installed.
)

set "RUN_PYW=%VENV_PYW%"
set "RUN_PY=%VENV_PY%"
echo.
echo Setup complete! Launching RVPC IDE...

:launch
if defined RUN_PYW (
    if exist "%RUN_PYW%" (
        start "" "%RUN_PYW%" "%APP%"
    ) else (
        start "" %RUN_PYW% "%APP%"
    )
) else (
    start "" /b %RUN_PY% "%APP%"
)
exit /b 0

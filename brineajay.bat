@echo off
cd /d "%~dp0"

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [INFO] Python not found. Installing Python...
    echo.
    REM Download and install Python
    powershell -Command "Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.12.0/python-3.12.0-amd64.exe' -OutFile '%TEMP%\python-installer.exe'"
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to download Python. Please install Python manually from https://python.org
        pause
        exit /b 1
    )
    start /wait "" "%TEMP%\python-installer.exe" /quiet InstallAllUsers=1 PrependPath=1
    if %errorlevel% neq 0 (
        echo [ERROR] Python installation failed. Please install Python manually.
        pause
        exit /b 1
    )
    echo [OK] Python installed successfully.
)

REM Ensure pip is available
python -m pip --version >nul 2>&1
if %errorlevel% neq 0 (
    python -m ensurepip --upgrade >nul 2>&1
)

REM Install Python dependencies
echo [INFO] Installing dependencies...
python -m pip install -r "%~dp0requirements.txt" -q
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install dependencies.
    pause
    exit /b 1
)
echo [OK] Dependencies installed.

REM Check if ffmpeg is installed
ffmpeg -version >nul 2>&1
if %errorlevel% neq 0 (
    echo [INFO] ffmpeg not found. Installing ffmpeg (required for high quality downloads)...
    winget install "FFmpeg (Essentials Build)" --accept-package-agreements --disable-interactivity >nul 2>&1
    if %errorlevel% neq 0 (
        echo [WARN] ffmpeg install failed. Higher qualities (720p+) may not work.
    ) else (
        echo [OK] ffmpeg installed successfully.
    )
)

REM Show banner
python "%~dp0banner.py"

REM Create downloads directory if not exists
if not exist "%~dp0downloads" mkdir "%~dp0downloads"

echo.
echo [OK] Starting server at http://localhost:5000
echo [OK] Open your browser and go to http://localhost:5000
echo [OK] Press Ctrl+C to stop the server
echo.

python "%~dp0app.py"

pause

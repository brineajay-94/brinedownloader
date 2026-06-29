$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $ProjectDir

# Check Python
$python = $null
try { $python = (Get-Command python -ErrorAction Stop).Source } catch {}
if (-not $python) {
    Write-Output "[INFO] Python not found. Installing Python..."
    $installer = "$env:TEMP\python-installer.exe"
    Invoke-WebRequest -Uri "https://www.python.org/ftp/python/3.12.0/python-3.12.0-amd64.exe" -OutFile $installer -UseBasicParsing
    Start-Process -Wait -FilePath $installer -ArgumentList "/quiet InstallAllUsers=1 PrependPath=1"
    $env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User")
    Write-Output "[OK] Python installed."
}

# Install deps
Write-Output "[INFO] Installing dependencies..."
python -m pip install -r "$ProjectDir\requirements.txt" -q
Write-Output "[OK] Dependencies installed."

# Check ffmpeg
try { $null = Get-Command ffmpeg -ErrorAction Stop } catch {
    Write-Output "[INFO] ffmpeg not found. Installing ffmpeg (required for high quality)..."
    winget install "FFmpeg (Essentials Build)" --accept-package-agreements --disable-interactivity | Out-Null
    $env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User")
    Write-Output "[OK] ffmpeg installed."
}

# Show banner
python "$ProjectDir\banner.py"

# Create downloads dir
if (-not (Test-Path "$ProjectDir\downloads")) { New-Item -ItemType Directory -Path "$ProjectDir\downloads" -Force | Out-Null }

Write-Output ""
Write-Output "[OK] Starting server at http://localhost:5000"
Write-Output "[OK] Open your browser and go to http://localhost:5000"
Write-Output "[OK] Press Ctrl+C to stop the server"
Write-Output ""

python "$ProjectDir\app.py"
pause

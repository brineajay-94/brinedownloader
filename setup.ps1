$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path

# Add project directory to user PATH
$currentPath = [Environment]::GetEnvironmentVariable("Path", "User")
if ($currentPath -split ";" -notcontains $ProjectDir) {
    $newPath = $currentPath + ";" + $ProjectDir
    [Environment]::SetEnvironmentVariable("Path", $newPath, "User")
    Write-Output "[OK] Added '$ProjectDir' to your PATH"
    Write-Output "[OK] Restart your terminal, then type 'brineajay' from anywhere to start the server"
} else {
    Write-Output "[OK] '$ProjectDir' is already in your PATH"
}

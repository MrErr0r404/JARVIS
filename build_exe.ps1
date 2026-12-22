# Builds Jarvis.exe (the launcher) into this folder.  Run:  .\build_exe.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
.\.venv\Scripts\python.exe make_icon.py
.\.venv\Scripts\pyinstaller.exe launcher.py --onefile --noconsole --name Jarvis `
    --icon "$PSScriptRoot\assets\jarvis.ico" --distpath . --workpath build --specpath build --clean -y
Remove-Item -Recurse -Force build
Write-Host "Built Jarvis.exe"

<#
Start-dev.ps1

Opens two new PowerShell windows:
- One runs the backend Flask app (keeps it running and shows logs)
- One serves the `health/template` folder over a simple static HTTP server (port 8000)

Usage: Right-click -> Run with PowerShell, or from an elevated PowerShell run:
  .\scripts\start-dev.ps1

#>

$repoRoot = Split-Path -Parent $PSScriptRoot

$backendDir = Join-Path $repoRoot 'backend'
$staticServeDir = $repoRoot
$venvPython = Join-Path $repoRoot '.venv\Scripts\python.exe'

if (Test-Path $venvPython) {
  $pythonCmd = $venvPython
} else {
  $pythonCmd = 'py -3'
}

Write-Host "Starting backend in new window: $backendDir"
Start-Process -FilePath powershell -ArgumentList "-NoExit","-Command","cd '$backendDir'; & '$pythonCmd' app.py" -WorkingDirectory $backendDir

Start-Sleep -Milliseconds 400

Write-Host "Starting static server from project root on port 8000"
Start-Process -FilePath powershell -ArgumentList "-NoExit","-Command","cd '$staticServeDir'; & '$pythonCmd' -m http.server 8000" -WorkingDirectory $staticServeDir

Write-Host "Launched backend and static server. Open http://127.0.0.1:8000/template/unified-health-dashboard.html in your browser."

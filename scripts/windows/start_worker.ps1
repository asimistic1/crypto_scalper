$ErrorActionPreference = "Stop"
$Root = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
Set-Location $Root
$LogDir = Join-Path $Root "logs"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$VenvPy = Join-Path $Root "venv\Scripts\python.exe"
$env:PYTHONPATH = "."
Get-ChildItem $LogDir -Filter "*.log" -ErrorAction SilentlyContinue |
    Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-14) } |
    Remove-Item -Force -ErrorAction SilentlyContinue

while ($true) {
    $log = Join-Path $LogDir ("worker_{0:yyyy-MM-dd}.log" -f (Get-Date))
    $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Add-Content $log "[$ts] starting alert worker"
    & $VenvPy -m services.alert_worker 2>&1 | Tee-Object -FilePath $log -Append
    Add-Content $log "[$ts] worker exited; sleep 10s"
    Start-Sleep -Seconds 10
}
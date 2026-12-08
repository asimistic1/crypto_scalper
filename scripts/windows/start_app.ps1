# Restart loop for Streamlit (127.0.0.1 only — see .streamlit/config.toml)
$ErrorActionPreference = "Stop"
$Root = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
Set-Location $Root
$LogDir = Join-Path $Root "logs"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$VenvPy = Join-Path $Root "venv\Scripts\python.exe"
$env:PYTHONPATH = "."
# Remove logs older than 14 days
Get-ChildItem $LogDir -Filter "*.log" -ErrorAction SilentlyContinue |
    Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-14) } |
    Remove-Item -Force -ErrorAction SilentlyContinue

while ($true) {
    $log = Join-Path $LogDir ("streamlit_{0:yyyy-MM-dd}.log" -f (Get-Date))
    $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Add-Content $log "[$ts] starting streamlit"
    & $VenvPy -m streamlit run streamlit_app.py --server.address 127.0.0.1 --server.port 8501 2>&1 | Tee-Object -FilePath $log -Append
    Add-Content $log "[$ts] exited; sleep 10s"
    Start-Sleep -Seconds 10
}
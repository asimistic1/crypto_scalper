$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Write-Host "=== Crypto Scalper status ==="
Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "*crypto-scalper*" } | Format-Table Id, ProcessName, Path -AutoSize
Write-Host "`nTailscale serve:"
tailscale serve status 2>$null
Write-Host "`nFunnel (must be OFF):"
tailscale funnel status 2>$null
$hb = Join-Path $Root "data\worker_heartbeat.json"
if (Test-Path $hb) {
    Write-Host "`nWorker heartbeat:"
    Get-Content $hb
} else {
    Write-Host "`nNo worker heartbeat at $hb"
}
& (Join-Path $Root "venv\Scripts\python.exe") (Join-Path $Root "tools\check_tailscale.py")
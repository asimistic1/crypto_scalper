# Register logon tasks (current user, no admin required for per-user tasks)
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$AppPs1 = Join-Path $Root "scripts\windows\start_app.ps1"
$WorkerPs1 = Join-Path $Root "scripts\windows\start_worker.ps1"

$actionApp = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$AppPs1`""
$actionWorker = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$WorkerPs1`""
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$settings = New-ScheduledTaskSettingsSet -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) -AllowStartIfOnBatteries

Register-ScheduledTask -TaskName "CryptoScalper-App" -Action $actionApp -Trigger $trigger -Settings $settings -Description "Crypto Scalper Streamlit" -Force
Register-ScheduledTask -TaskName "CryptoScalper-AlertWorker" -Action $actionWorker -Trigger $trigger -Settings $settings -Description "Telegram alert worker" -Force

Write-Host "Installed tasks CryptoScalper-App and CryptoScalper-AlertWorker for user $env:USERNAME"
Write-Host "Run uninstall_tasks.ps1 to remove. Start manually with start_app.ps1 / start_worker.ps1."
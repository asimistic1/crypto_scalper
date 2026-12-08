Unregister-ScheduledTask -TaskName "CryptoScalper-App" -Confirm:$false -ErrorAction SilentlyContinue
Unregister-ScheduledTask -TaskName "CryptoScalper-AlertWorker" -Confirm:$false -ErrorAction SilentlyContinue
Write-Host "Removed CryptoScalper scheduled tasks (if present)."
# Operations — backups and restore

## Automatic backups

The alert worker runs `services.backup.backup_databases()` **once per UTC day**. Each SQLite file in `DATA_DIR` is copied with the [online backup API](https://www.sqlite.org/backup.html) while the app/worker are running.

- **journal.db**, **alerts.db**, **settings.db** → `BACKUP_DIR` (default: `data/backups/`)
- Filenames: `YYYY-MM-DD_<dbname>`
- After each copy: `PRAGMA integrity_check` must return `ok`
- Files older than **BACKUP_RETENTION_DAYS** (default 14) are deleted

### Cloud-synced backup folder (optional)

Point `BACKUP_DIR` in `.env` at a folder synced by OneDrive, Google Drive, etc. (e.g. `C:\Users\you\OneDrive\CryptoScalper-Backups`). Use a **private** synced folder, not a shared link.

## Manual backup

```powershell
cd C:\Users\malik\Desktop\crypto-scalper
.\venv\Scripts\python.exe -c "from services.backup import backup_databases; print(backup_databases())"
```

## Restore (Windows or Linux)

1. Stop the Streamlit app and alert worker.
2. Copy backup files over the live DBs in `DATA_DIR` (rename so names are exactly `journal.db`, `alerts.db`, `settings.db`).
3. Optional sanity check:

   ```bash
   sqlite3 data/journal.db "PRAGMA integrity_check;"
   ```

4. Start the worker and app again.

Keep a copy of the current `data/` folder before overwriting.

## Logs

Windows restart scripts write to `logs/streamlit_YYYY-MM-DD.log` and `logs/worker_YYYY-MM-DD.log`. Delete logs older than 14 days manually or with Task Scheduler — they are gitignored.

## Worker heartbeat

`DATA_DIR/worker_heartbeat.json` — updated every ~10 s while the worker runs. Settings page shows status; `scripts/windows/status.ps1` prints the file.
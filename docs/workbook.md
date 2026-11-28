# Excel integration
The master is the original XLSX in Drive; no public sharing or native conversion is required. Enable Google Drive API in the existing OAuth project, then authorize a separate read-only token:
```bash
bash scripts/workbook.sh authorize --file-id YOUR_DRIVE_FILE_ID
bash scripts/workbook.sh prepare
```
The prepare command writes a separate private upgraded XLSX under data/. Review it and upload it as a new version of the original Drive file (Manage versions), preserving the file ID. It does not change Drive remotely. Keep a copy of the original. Existing columns, raw dates and original dashboard are preserved; a Live Summary sheet is added. Journeys starts empty; enter actual trips yourself. New rows require unique permanent IDs; never change existing IDs. 
```bash
bash scripts/workbook.sh sync
```
Or use Settings > Sync Excel. The app downloads only the configured workbook with read-only OAuth. Initial migration links matching legacy row hashes, preserves local evidence and flags ambiguous matches rather than inserting duplicates. Later syncs compare the last workbook snapshot to local values and incoming values. Conflicting rows are skipped; missing workbook rows are reported, never deleted. Resolve conflicts manually before retrying. Workbook sync is manual, not an always-running cloud service. Back up SQLite before initial sync using scripts/update.sh. No private file ID or content belongs in GitHub.

# Local data management

Default database: `data/atlas.sqlite`. Override with `ATLAS_DB` or CLI `--db`. Never upload the database to the public repository.

## Reconciliation workflow

1. Stop the app with Ctrl+C.
2. Run `bash scripts/reconcile.sh` for aggregate counts and `--details` for private candidate IDs.
3. Run `bash scripts/reconcile.sh --apply` to normalize and merge eligible evidence.
4. Restart via `bash scripts/update.sh`. Review remaining groups in Discover.

The preview does not write. Apply backs up the entire SQLite database to `data/backups/reconcile-*.sqlite`, validates backup integrity, and commits changes atomically. These dedicated backups are not pruned by the updater's ten-file automatic backup retention.

Safe merges require canonical name, compatible geography and dates, known country, and either matching precise dates or identical source evidence. Different years, conflicting geography and fuzzy names alone are not merged. No candidate is automatically confirmed. Only pending candidates can be removed by merges.

## Export and recovery

Settings exports active travel records to JSON or Excel. JSON restore adds missing IDs without replacing existing ones; it is not a full database restore. Trash and dismissed candidates can be recovered; journaled merges can be undone in reverse order if the retained record is unchanged. Older archived merges recover the candidate only.

For full recovery, stop all processes using the database. Preserve the current database separately, then restore a verified SQLite backup using SQLite's backup mechanism. Keep backup files private and do not restore over a live server. Reconciliation backups are retained until manually removed.

Existing legacy image files are not automatically deleted. New photo storage is disabled.

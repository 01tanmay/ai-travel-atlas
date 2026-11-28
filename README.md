# TravelAtlas

Local-first global travel history, goals and planning. FastAPI, SQLite, native browser JS. No paid services required. Personal data never belongs in this public repo.

## macOS / IntelliJ IDEA

```bash
bash scripts/setup.sh
bash scripts/start.sh
```
Open http://127.0.0.1:8000. Keep the server on localhost: no authentication yet.

Optional private imports:
```bash
.venv/bin/python -m backend.import_excel ~/Downloads/Travel_Atlas_Overview.xlsx
.venv/bin/python -m backend.import_json ~/Downloads/upcoming_trip.json
.venv/bin/python -m backend.import_albums ~/Downloads/Takeout/archive_browser.html
```
Album command lists names only; use --select with quoted exact album names to import selected candidates, then edit them in Discover. Album titles are not proof of visits. Unchanged rows are repeat-safe; modified spreadsheet rows may create duplicates. Map is downloaded from Natural Earth during setup and is not authoritative for disputed borders. If unavailable, history still works.

Live Gmail/Calendar, photo GPS extraction, React, and cloud authentication are future work.

# TravelAtlas v0.4
Local-first travel history, planning, discovery and photo memories. React + TypeScript + Leaflet, FastAPI and SQLite. No personal data in this public repository.

## Setup on macOS / IntelliJ IDEA
Requires Python and Node.js/npm. Use your approved package index. On a personal device where permitted:
    ATLAS_PIP_INDEX_URL=https://pypi.org/simple bash scripts/setup.sh
    bash scripts/verify.sh
    bash scripts/start.sh
Open http://127.0.0.1:8000. Existing SQLite data remains unchanged.

## Discovery
    bash scripts/sync.sh albums --path "$HOME/Downloads/Takeout/archive_browser.html" --model llama3.2:3b
    .venv/bin/python -m pip install -r requirements-google.txt
Place a desktop OAuth client file in data/credentials.json, enable Gmail and Calendar APIs and authorize read-only access:
    bash scripts/sync.sh gmail --model llama3.2:3b
    bash scripts/sync.sh calendar --model llama3.2:3b
For metadata use sync.sh metadata --path /path/to/archive.zip. For actual images use python -m backend.import_media /path/to/selected/travel/photos. It copies selected JPG/PNG/WebP files into ignored local data/media; no upload. Set a trip cover using the local /api/media/ URL from a photo record. Do not expose the unauthenticated server publicly.
Maps use locally downloaded Natural Earth country and admin-1 boundaries; city markers use saved latitude/longitude, not guessed coordinates. Some regions may have different names. No external map tiles. Album titles and bookings are candidates, never proof of a visit. Existing raw album candidates are not deleted automatically.

# TravelAtlas
Local-first travel history, journeys, collections and AI-assisted evidence review. No photo storage, paid map tiles or cloud service required.
## Run
On macOS with Python, Node and an approved package index: `bash scripts/update.sh`. For an explicitly permitted public PyPI override use `ATLAS_PIP_INDEX_URL=https://pypi.org/simple bash scripts/update.sh`.
The updater backs up SQLite (retains 10 recent automatic backups), verifies and starts on localhost.
## Evidence
Google Photos album titles, read-only Gmail and Calendar, and local Ollama. Keep OAuth files and travel data under ignored data/. Evidence is not proof of travel. Settings supports record export, additive JSON restore and recovery of deleted/dismissed candidates.
## Maps
Natural Earth country and administrative boundaries, GeoNames city centres, no paid tiles. Missing coordinates do not prevent browsing. See DEPLOYMENT.md for private instances.

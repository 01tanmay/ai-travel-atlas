# Local discovery
Start Ollama and choose an installed model (ollama list). Run:
    .venv/bin/python -m backend.sync albums --path "$HOME/Downloads/Takeout/archive_browser.html" --model YOUR_MODEL
For Google, install requirements-google.txt from an approved index, create a desktop OAuth client with Gmail and Calendar APIs enabled, save its credentials under data/credentials.json. Run backend.sync gmail or calendar with --model YOUR_MODEL. The first run opens consent. Gmail uses subject/date only; Calendar uses title/location/date. Default limit 100. No email bodies or attachments are sent. All model inputs stay on localhost. Model outputs remain candidates.
For ZIP sidecars: python -m backend.sync metadata --path /path/to/archive.zip. No extraction. Photos endpoint shows metadata, not actual images. GPS remains private. Same-year candidate links are suggestions, not automatic merges. Exact matching dates can attach evidence automatically.

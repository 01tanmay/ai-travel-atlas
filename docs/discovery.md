# AI discovery and evaluation

Ollama runs locally; install a model such as `llama3.2:3b` before syncing. Google OAuth uses read-only Gmail and Calendar scopes. Keep the desktop OAuth client in `data/credentials.json` and the token in `data/google-token.json`.

```bash
bash scripts/sync.sh albums --path "$HOME/Downloads/Takeout/archive_browser.html"
bash scripts/sync.sh gmail
bash scripts/sync.sh calendar
```

The UI can synchronize previously authorized sources. Gmail subject and snippet, Calendar title/location/date, and album titles are passed to the local model. No photo archive extraction or uploads are needed. Fingerprints avoid repeated inference; retrieval scans past processed evidence, not a persistent provider cursor.

Exact dated matches may attach evidence; ambiguous candidates require human review. See [reconciliation](data-management.md).

## Evaluation

```bash
.venv/bin/python -m backend.evaluation --model llama3.2:3b
```

Uses synthetic examples and reports destination-level precision, recall and F1. It is not a measured guarantee of accuracy on personal data. CI tests the metric calculation, not live Ollama output.

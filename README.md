# TravelAtlas

Local-first travel history and AI-assisted discovery, by UpsideCurve Labs. Build a personal atlas without storing photographs or relying on paid AI or map APIs.

[![Tests](https://github.com/01tanmay/ai-travel-atlas/actions/workflows/ci.yml/badge.svg)](https://github.com/01tanmay/ai-travel-atlas/actions/workflows/ci.yml)

## Quick start

Prerequisites: Python 3, Node.js/npm, Git; Ollama is needed only for AI discovery.

```bash
bash scripts/update.sh
```

Open http://127.0.0.1:8000. On a device where public PyPI is explicitly permitted, use `ATLAS_PIP_INDEX_URL=https://pypi.org/simple bash scripts/update.sh` if your configured index fails.

## Product direction

Excel is the master journal and the only required data-entry interface. The local website is optional, with four primary views: Home, Explore, Journeys and Bucket List. Advanced tools expose discovery, reconciliation, recovery and local editing; no advanced workflow is required after a trip. Sync Excel when opening the atlas if desired.

## Features

- Home: confirmed travel footprint and upcoming journeys.
- Explore: country/region navigation, offline maps and destination filters.
- Journeys: timeline, historical suggestions, cross-country journeys and linked visits.
- Collections: travel goals and achievement suggestions.
- Discover: album-title, Gmail and Calendar evidence, duplicate groups and transactional bulk review.
- Settings: JSON/Excel record exports, additive restore, trash and merge recovery.

## Reconcile your local database

Stop the server before applying. Preview first (read-only):

```bash
bash scripts/reconcile.sh
bash scripts/reconcile.sh --details
```

Apply conservative normalization and safe merges with a separate verified SQLite backup:

```bash
bash scripts/reconcile.sh --apply
bash scripts/update.sh
```

The detailed preview contains private names and IDs; do not commit or publish it. Similar spelling or the same year alone never authorizes automatic merging.

## Documentation

- [Architecture](docs/architecture.md)
- [Local data and reconciliation](docs/data-management.md)
- [AI discovery and evaluation](docs/discovery.md)
- [Testing and acceptance](docs/testing.md)
- [Private deployment](DEPLOYMENT.md)

## Privacy and cost

The default server binds to localhost. SQLite, credentials, maps and backups remain under ignored local paths. No photo upload or external inference service is required. Public hosting is optional and not provisioned; provider charges are possible. Do not commit private data.

## Excel master workbook
See [workbook synchronization](docs/workbook.md) for read-only Drive authorization, upgrading the existing XLSX and stable-ID synchronization.

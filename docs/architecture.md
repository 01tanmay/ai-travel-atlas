# Architecture

React + TypeScript + Vite provides the browser UI. Leaflet renders Natural Earth boundaries without external tiles. FastAPI exposes JSON endpoints and serves the built frontend. SQLite stores visits, goals, trips and evidence/recovery tables. GeoNames provides city-centre coordinates; missing coordinates remain valid records.

```mermaid
flowchart LR
 UI[React UI] --> API[FastAPI]
 API --> DB[(SQLite)]
 API --> GEO[Offline geography]
 Gmail[Read-only Gmail] --> Sync[Local discovery]
 Calendar[Read-only Calendar] --> Sync
 Albums[Album titles] --> Sync
 Sync --> LLM[Local Ollama]
 LLM --> DB
 CLI[Reconciliation CLI] --> DB
```

Confirmed visits and pending candidates are separate statuses. Evidence is not proof of completed travel. Journey suggestions are reviewed before saving. Shared multi-tenant SaaS is not implemented; private deployments isolate instances and database volumes.

The reconciliation module is shared between the API and CLI. The CLI previews on a read-only connection, and apply uses a reserved writer transaction and verified backup. Merge journals support rollback if the retained record has not changed.

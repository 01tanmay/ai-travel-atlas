# Testing and acceptance

```bash
bash scripts/verify.sh
```

Runs dependency checks, Python unit/integration tests and the production TypeScript build. Browser tests require Playwright and Chromium; CI installs these and provisions world boundaries before running `python tests/browser_smoke.py`. All test data is synthetic and isolated from personal SQLite data.

Previous verified baseline: commit ac8e1e5, 35 backend tests, frontend build and seeded browser smoke test passed. See [CI run](https://github.com/01tanmay/ai-travel-atlas/actions/runs/46134417154). Latest status is shown by the README badge.

Manual acceptance: check dashboard counts, Explore country/region and layer filters, Discover alias grouping and bulk correction, safe merge and undo, journey linking, collection progress, JSON/Excel exports, responsive layout and dark theme. Check local geographic coverage and Ollama output separately. Live Google OAuth, actual private records, full accessibility conformance and comprehensive load testing are not covered by CI.

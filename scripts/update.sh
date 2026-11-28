#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

# Reload the script once after pulling, so future script changes take effect.
if [ "${ATLAS_UPDATE_RELOADED:-0}" != 1 ]; then
  echo '[1/4] Updating TravelAtlas'
  git pull --ff-only origin main
  export ATLAS_UPDATE_RELOADED=1
  exec bash scripts/update.sh
fi

echo '[2/4] Checking environment and geographic data'
if [ ! -x .venv/bin/python ] || [ ! -d frontend/node_modules ] || [ ! -s frontend/world.geojson ] || [ ! -s data/maps/regions.geojson ]; then
  bash scripts/setup.sh
fi
if [ ! -s data/maps/cities15000.zip ] || ! .venv/bin/python -m zipfile -t data/maps/cities15000.zip >/dev/null 2>&1; then
  bash scripts/geodata.sh
fi

echo '[3/4] Verifying and building'
bash scripts/verify.sh

echo '[4/4] Starting TravelAtlas'
port="${PORT:-8000}"
if ! .venv/bin/python - "$port" <<'PY'
import socket,sys
with socket.socket() as s:
    try: s.bind(('127.0.0.1',int(sys.argv[1])))
    except OSError: sys.exit(1)
PY
then
  echo "Port $port unavailable. Stop your existing server with Ctrl+C and retry, or set PORT=8001." >&2
  exit 1
fi
echo "Open http://127.0.0.1:$port"
exec bash scripts/start.sh

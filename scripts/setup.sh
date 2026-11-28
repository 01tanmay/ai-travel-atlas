#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
fi
pip_args=()
if [ -n "${ATLAS_PIP_INDEX_URL:-}" ]; then
  pip_args+=(--index-url "$ATLAS_PIP_INDEX_URL")
fi
if ! .venv/bin/python -m pip install "${pip_args[@]}" --retries 1 --timeout 20 -r requirements.txt; then
  echo "Dependency installation failed. Check the configured package index and network access." >&2
  echo "Use an approved package index; on a personal device you may set ATLAS_PIP_INDEX_URL explicitly." >&2
  exit 1
fi
.venv/bin/python -m pip check
mkdir -p data/imports
.venv/bin/python -m unittest discover -s tests -v
if [ ! -s frontend/world.geojson ]; then
  tmp="$(mktemp)"
  trap 'rm -f "$tmp"' EXIT
  if curl --fail --silent --show-error --location 'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson' -o "$tmp"; then
    .venv/bin/python - "$tmp" <<'PY'
import json,sys
from pathlib import Path
j=json.loads(Path(sys.argv[1]).read_text())
for f in j['features']:
 p=f['properties']; f['properties']={'name':p.get('ADMIN',p.get('NAME',''))}
Path('frontend/world.geojson').write_text(json.dumps(j))
PY
  else
    echo "Map download unavailable; other pages still work."
  fi
fi

if ! command -v npm >/dev/null; then
  echo "Node.js and npm required for React build." >&2
  exit 1
fi
(cd frontend && npm install --no-audit --no-fund && npm run build)
mkdir -p data/maps
if [ ! -s data/maps/regions.geojson ]; then
  region_tmp="$(mktemp)"
  if curl --fail --silent --show-error --location 'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_admin_1_states_provinces.geojson' -o "$region_tmp"; then
    .venv/bin/python - "$region_tmp" <<'PY'
import json,sys
from pathlib import Path
j=json.loads(Path(sys.argv[1]).read_text())
for f in j['features']:
 p=f['properties'];f['properties']={'name':p.get('name_en') or p.get('name'),'country':p.get('admin')}
Path('data/maps/regions.geojson').write_text(json.dumps(j))
PY
  else
    echo "Regional boundaries unavailable; country map still works."
  fi
  rm -f "$region_tmp"
fi

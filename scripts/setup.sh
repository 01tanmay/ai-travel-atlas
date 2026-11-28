#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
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

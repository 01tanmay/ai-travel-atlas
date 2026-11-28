#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p data/maps
tmp="$(mktemp)"
trap 'rm -f "$tmp"' EXIT
curl --fail --location --retry 2 https://download.geonames.org/export/dump/cities15000.zip -o "$tmp"
.venv/bin/python -m zipfile -t "$tmp"
mv "$tmp" data/maps/cities15000.zip
echo 'Offline GeoNames gazetteer installed. Attribution: GeoNames, CC BY 4.0.'

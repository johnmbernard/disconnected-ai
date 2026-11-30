#!/usr/bin/env bash
# Download a backpack-sized Kiwix ZIM for the climate-change demo.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="${ROOT}/data/zim/wikipedia_en_climate-change_mini.zim"
URL="https://download.kiwix.org/zim/wikipedia/wikipedia_en_climate-change_mini_2026-10.zim"
mkdir -p "$(dirname "$DEST")"
if [[ -f "$DEST" ]]; then
  echo "Already present: $DEST"
  ls -lh "$DEST"
  exit 0
fi
echo "Downloading $URL"
curl -L --fail --retry 3 -o "$DEST" "$URL"
ls -lh "$DEST"

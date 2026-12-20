#!/usr/bin/env bash
set -euo pipefail

# Build all six static BC Sans 2.0 TTFs from UFO 3 sources with exact
# geometry, hinting, UNSCALED_COMPONENT_OFFSET (0x1000) composite parity,
# and official DSIG + Mac Roman cmap parity.
REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_ROOT"

mkdir -p fonts

for ufo in sources/BCSans-*.ufo; do
  name="$(basename "$ufo" .ufo)"
  echo "Building fonts/${name}.ttf from ${ufo}..."
  fontmake -u "$ufo" -o ttf --output-path "fonts/${name}.ttf" --keep-overlaps --keep-direction
done

python3 scripts/06_fix_composite_flags.py fonts/BCSans-*.ttf
python3 scripts/08_build_legacy.py --input-dir fonts --output-dir fonts

echo "Done. Built faithful BC Sans 2.0 TTFs (including DSIG + Mac Roman cmap):"
ls -lh fonts/*.ttf

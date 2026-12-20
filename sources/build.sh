#!/usr/bin/env bash
set -euo pipefail

# Build all six static BC Sans 2.0 TTFs from UFO 3 sources with exact
# geometry, hinting, and UNSCALED_COMPONENT_OFFSET (0x1000) composite parity.
# Pass `--legacy` to also emit legacy-compatible TTFs (with DSIG + Mac Roman
# cmap for Microsoft Office 2010-2013 & legacy systems) under `build/legacy/`.
REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_ROOT"

BUILD_LEGACY=0
for arg in "$@"; do
  case "$arg" in
    --legacy) BUILD_LEGACY=1 ;;
    *)
      echo "Unknown option: $arg (supported: --legacy)" >&2
      exit 2
      ;;
  esac
done

mkdir -p fonts

for ufo in sources/BCSans-*.ufo; do
  name="$(basename "$ufo" .ufo)"
  echo "Building fonts/${name}.ttf from ${ufo}..."
  fontmake -u "$ufo" -o ttf --output-path "fonts/${name}.ttf" \
    --keep-overlaps --keep-direction \
    --filter DecomposeTransformedComponentsFilter \
    --filter FlattenComponentsFilter
done

python3 scripts/06_fix_composite_flags.py fonts/BCSans-*.ttf
python3 scripts/10_fix_smart_dropout.py fonts/BCSans-*.ttf

echo "Done. Built modern Google Fonts TTFs:"
ls -lh fonts/*.ttf

if [[ "$BUILD_LEGACY" -eq 1 ]]; then
  echo "Building legacy-compatible TTFs (DSIG + Mac Roman cmap) into build/legacy/..."
  python3 scripts/08_build_legacy.py --input-dir fonts --output-dir build/legacy
  ls -lh build/legacy/*.ttf
fi

#!/usr/bin/env bash
set -euo pipefail

mkdir -p fonts

for ufo in sources/BCSans-*.ufo; do
  name="$(basename "$ufo" .ufo)"
  echo "Building fonts/${name}.ttf from ${ufo}..."
  fontmake -u "$ufo" -o ttf --output-path "fonts/${name}.ttf" --keep-overlaps --keep-direction
done

echo "Done. Built fonts:"
ls -lh fonts/*.ttf

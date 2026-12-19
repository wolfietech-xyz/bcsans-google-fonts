"""Ensure composite components in rebuilt TTFs carry UNSCALED_COMPONENT_OFFSET
(0x1000) to match the official BC Sans 2.0 FontLab binaries and prevent
offset-scaling ambiguity on Apple CoreText (macOS/iOS).
"""
import sys
from pathlib import Path
from fontTools.ttLib import TTFont

UNSCALED_COMPONENT_OFFSET = 0x1000
SCALED_COMPONENT_OFFSET = 0x0800


def fix_ttf(path: Path) -> int:
    font = TTFont(path)
    glyf = font["glyf"]
    updated = 0
    for gn in font.getGlyphOrder():
        g = glyf[gn]
        if not g.isComposite():
            continue
        changed = False
        for comp in g.components:
            if not (comp.flags & (UNSCALED_COMPONENT_OFFSET | SCALED_COMPONENT_OFFSET)):
                comp.flags |= UNSCALED_COMPONENT_OFFSET
                changed = True
        if changed:
            updated += 1
    if updated:
        font.save(path)
    return updated


def main() -> None:
    paths = [Path(p) for p in sys.argv[1:]]
    if not paths:
        repo = Path(__file__).resolve().parent.parent
        paths = sorted((repo / "fonts").glob("BCSans-*.ttf"))
    for p in paths:
        n = fix_ttf(p)
        print(f"  {p.name}: set 0x1000 on {n} composite glyphs")


if __name__ == "__main__":
    main()

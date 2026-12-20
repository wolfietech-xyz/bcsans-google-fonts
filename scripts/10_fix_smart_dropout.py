"""Append standard TrueType smart-dropout control bytecode to the `prep` table
so compiled TTFs pass Fontspector's `smart_dropout` check while preserving all
existing hinting instructions.
"""
import sys
from pathlib import Path
from fontTools.ttLib import TTFont

# PUSHW[0] 511, SCANCTRL, PUSHB[0] 4, SCANTYPE
SMART_DROPOUT_BYTES = bytes.fromhex("b801ff85b0048d")


def fix_prep(ttf_path: Path) -> bool:
    font = TTFont(ttf_path)
    if "prep" not in font:
        return False
    cur = font["prep"].program.getBytecode()
    if cur.endswith(SMART_DROPOUT_BYTES):
        return False
    font["prep"].program.fromBytecode(cur + SMART_DROPOUT_BYTES)
    font.save(ttf_path)
    return True


def main() -> None:
    paths = [Path(p) for p in sys.argv[1:]]
    if not paths:
        repo = Path(__file__).resolve().parent.parent
        paths = sorted((repo / "fonts").glob("BCSans-*.ttf"))
    for p in paths:
        changed = fix_prep(p)
        print(f"  {p.name}: smart_dropout {'appended' if changed else 'already present'}")


if __name__ == "__main__":
    main()

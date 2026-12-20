"""Build opt-in legacy-compatible BC Sans 2.0 TTFs into `build/legacy/`.

Injects legacy compatibility tables omitted from modern Google Fonts builds:
  1. Standard 8-byte empty `DSIG` table (`ulVersion=1, usFlag=1, usNumSigs=0`)
     so Microsoft Office 2010-2013 and older Windows GDI apps recognize the
     TrueType font as OpenType and activate GSUB/GPOS shaping features.
  2. Legacy Mac Roman `cmap` subtable (`platformID=1, platEncID=0, format=6`)
     for pre-OS X / legacy Mac parsers.
  3. Ensures `UNSCALED_COMPONENT_OFFSET` (`0x1000`) is set on all composite
     components for Apple CoreText parity.

Output defaults to `build/legacy/` (gitignored) so `fonts/` stays clean for
modern OpenType / Google Fonts onboarding.
"""
import argparse
from pathlib import Path
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable

REPO = Path(__file__).resolve().parent.parent
UNSCALED_COMPONENT_OFFSET = 0x1000
SCALED_COMPONENT_OFFSET = 0x0800


def add_dummy_dsig(font: TTFont) -> None:
    dsig = newTable("DSIG")
    dsig.ulVersion = 1
    dsig.usFlag = 1
    dsig.usNumSigs = 0
    dsig.signatureRecords = []
    font["DSIG"] = dsig


def add_mac_roman_cmap(font: TTFont) -> int:
    uni_cmap = font.getBestCmap() or {}
    mapping: dict[int, str] = {}
    for code in range(256):
        # Apple Mac Roman 0xBD maps to U+2126 OHM SIGN when present (else U+03A9).
        if code == 0xBD and 0x2126 in uni_cmap:
            mapping[code] = uni_cmap[0x2126]
            continue
        try:
            u = ord(bytes([code]).decode("mac_roman"))
        except UnicodeDecodeError:
            continue
        gname = uni_cmap.get(u)
        if gname is not None:
            mapping[code] = gname

    # Remove any existing platformID=1, platEncID=0 subtable before adding
    cmap_table = font["cmap"]
    cmap_table.tables = [
        t for t in cmap_table.tables if not (t.platformID == 1 and t.platEncID == 0)
    ]
    sub = CmapSubtable.newSubtable(6)
    sub.platformID = 1
    sub.platEncID = 0
    sub.language = 0
    sub.cmap = mapping
    cmap_table.tables.append(sub)
    cmap_table.tables.sort(key=lambda t: (t.platformID, t.platEncID, t.language))
    return len(mapping)


def ensure_composite_flags(font: TTFont) -> None:
    glyf = font["glyf"]
    for gn in font.getGlyphOrder():
        g = glyf[gn]
        if not g.isComposite():
            continue
        for comp in g.components:
            if not (comp.flags & (UNSCALED_COMPONENT_OFFSET | SCALED_COMPONENT_OFFSET)):
                comp.flags |= UNSCALED_COMPONENT_OFFSET


def build_legacy_ttf(src_path: Path, dst_path: Path) -> int:
    font = TTFont(src_path)
    ensure_composite_flags(font)
    add_dummy_dsig(font)
    mac_count = add_mac_roman_cmap(font)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    if src_path.resolve() == dst_path.resolve():
        tmp_path = dst_path.with_suffix(".tmp.ttf")
        font.save(tmp_path)
        font.close()
        tmp_path.replace(dst_path)
    else:
        font.save(dst_path)
        font.close()
    return mac_count


def main() -> None:
    parser = argparse.ArgumentParser(description="Build legacy-compatible BC Sans TTFs (DSIG + Mac Roman cmap).")
    parser.add_argument("--input-dir", type=Path, default=REPO / "fonts", help="Directory containing compiled modern TTFs.")
    parser.add_argument("--output-dir", type=Path, default=REPO / "build" / "legacy", help="Output directory for legacy TTFs.")
    args = parser.parse_args()

    src_fonts = sorted(args.input_dir.glob("BCSans-*.ttf"))
    if not src_fonts:
        raise SystemExit(f"No BCSans-*.ttf files found in {args.input_dir}. Run the normal build first.")

    for src in src_fonts:
        dst = args.output_dir / src.name
        mac_count = build_legacy_ttf(src, dst)
        print(f"  {dst.relative_to(REPO) if dst.is_relative_to(REPO) else dst}: DSIG added, Mac Roman cmap={mac_count} entries")


if __name__ == "__main__":
    main()

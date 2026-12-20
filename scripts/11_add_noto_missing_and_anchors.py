"""Port 4 missing Latin Extended-D glyphs from latest Google Fonts Noto Sans
(U+A7C4, U+A7C6, U+A7C7, U+A7C8) instanced at matching static weights
(wght=300, 400, 700, wdth=100), and add the 15 missing GPOS top mark anchors
(3 Latin + 12 Cyrillic) to clear 6 of 9 `shape_languages` and 2 of 9
`case_mapping` Fontspector failures.
"""
import re
from pathlib import Path

import ufoLib2
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

REPO = Path(__file__).resolve().parent.parent
SOURCES_DIR = REPO / "sources"
NOTO_VF_DIR = Path(r"c:\Users\tyell\antigrav\projects\googe-fonts\ofl\notosans")

STYLE_SPECS = [
    ("BCSans-Light", "NotoSans[wdth,wght].ttf", 300),
    ("BCSans-LightItalic", "NotoSans-Italic[wdth,wght].ttf", 300),
    ("BCSans-Regular", "NotoSans[wdth,wght].ttf", 400),
    ("BCSans-Italic", "NotoSans-Italic[wdth,wght].ttf", 400),
    ("BCSans-Bold", "NotoSans[wdth,wght].ttf", 700),
    ("BCSans-BoldItalic", "NotoSans-Italic[wdth,wght].ttf", 700),
]

PORT_CPS = [
    (0xA7C4, "uniA7C4"),
    (0xA7C6, "uniA7C6"),
    (0xA7C7, "uniA7C7"),
    (0xA7C8, "uniA7C8"),
]

# 3 Latin + 12 Cyrillic base glyphs missing top mark attachment in GPOS
TOP_ANCHOR_BASES = [
    "uniA78D", "uniA7B6", "uniA7B7",
    "uni0410", "uni0415", "uni041E", "uni042B",
    "uni0430", "uni0435", "uni043E", "uni044B",
    "uni04D8", "uni04D9", "uni04E8", "uni04E9",
]


def add_top_anchors(ufo: ufoLib2.Font) -> int:
    fea = ufo.features.text or ""
    # Find which markClass holds top marks (tildecomb / gravecomb / uni0304 / uni0306)
    m_mc = re.search(r"markClass\s+tildecomb\s+<anchor[^>]+>\s+(@MC_L\d+_\d+_\d+);", fea)
    if not m_mc:
        print(f"  WARNING: tildecomb markClass not found in {ufo.info.styleName}")
        return 0
    mc_name = m_mc.group(1)

    # Also check if uni0304 / uni0306 / gravecomb / acutecomb / uni0302 use any other markClass
    top_marks = ("tildecomb", "gravecomb", "acutecomb", "uni0302", "uni0304", "uni0306")
    top_classes = []
    for mk in top_marks:
        m = re.search(rf"markClass\s+{mk}\s+<anchor[^>]+>\s+(@MC_L\d+_\d+_\d+);", fea)
        if m and m.group(1) not in top_classes:
            top_classes.append(m.group(1))

    # Build lookup of cp -> glyphName in this UFO (since Cyrillic might have afii* or uni04* names)
    cp_to_gn = {u: g.name for g in ufo for u in g.unicodes}
    target_gns = []
    for name in TOP_ANCHOR_BASES:
        if name in ufo:
            target_gns.append(name)
        elif name.startswith("uni"):
            cp = int(name[3:], 16)
            if cp in cp_to_gn:
                target_gns.append(cp_to_gn[cp])

    added = 0
    insert_lines = []
    for gn in target_gns:
        if re.search(rf"\bpos\s+base\s+{re.escape(gn)}\b", fea):
            continue
        g = ufo[gn]
        b = g.getBounds(ufo)
        if b:
            ax = round((b[0] + b[2]) / 2.0)
            ay = round(b[3]) + 45
        else:
            ax = round(g.width / 2.0)
            ay = 580
        # Attach all top mark classes (usually just 1 class!)
        anchor_parts = " ".join(f"<anchor {ax} {ay}> mark {mc}" for mc in top_classes)
        insert_lines.append(f"  pos base {gn} {anchor_parts};")
        added += 1

    if insert_lines:
        pat = rf"(pos base I\b[^;]*mark\s+{re.escape(mc_name)}[^;]*;)"
        block = "\n".join(insert_lines)
        fea, count = re.subn(pat, lambda m: m.group(1) + "\n" + block, fea, count=1)
        if count == 0:
            print(f"  WARNING: anchor insertion point not found in {ufo.info.styleName}")
            return 0
        ufo.features.text = fea
    return added


def main() -> None:
    vf_cache: dict[str, TTFont] = {}
    for style, vf_name, wght in STYLE_SPECS:
        ufo_path = SOURCES_DIR / f"{style}.ufo"
        ufo = ufoLib2.Font.open(ufo_path)
        existing_cps = {u for g in ufo for u in g.unicodes}

        # Instance variable Noto Sans at exact static weight
        vf_path = NOTO_VF_DIR / vf_name
        inst = instantiateVariableFont(TTFont(vf_path), {"wght": wght, "wdth": 100})
        icmap = inst.getBestCmap()
        igset = inst.getGlyphSet()

        ported = 0
        for cp, dst_gn in PORT_CPS:
            if cp in existing_cps:
                continue
            src_gn = icmap[cp]
            g = ufo.newGlyph(dst_gn)
            g.width = inst["hmtx"][src_gn][0]
            g.unicodes = [cp]
            rec = DecomposingRecordingPen(igset)
            igset[src_gn].draw(rec)
            rec.replay(g.getPen())
            ported += 1

        # Keep public.glyphOrder synced
        order = list(ufo.lib.get("public.glyphOrder", []))
        seen = set(order)
        for gn in ufo.keys():
            if gn not in seen:
                order.append(gn)
                seen.add(gn)
        ufo.lib["public.glyphOrder"] = order

        anchors = add_top_anchors(ufo)
        ufo.save(ufo_path, overwrite=True)
        print(f"  {style}: ported {ported} Noto glyphs, added {anchors} GPOS top mark anchors")


if __name__ == "__main__":
    main()

"""Add the 5 remaining missing glyphs across all 6 styles on `bcsans-2.0-fixes`
while keeping all official BC Sans 2.0 vertical metrics, OS/2 flags, name records,
existing outlines, composites, and TrueType hinting untouched:

  - U+2212 MINUS SIGN (matched to `plus` width, span, stroke thickness, and optical center)
  - U+A7C4, U+A7C6, U+A7C7, U+A7C8 (Latin Extended-D, instanced from Google Fonts
    SIL OFL 1.1 NotoSans[wdth,wght] / NotoSans-Italic[wdth,wght] at wdth=100, wght=300/400/700)
"""
import math
from pathlib import Path

import ufoLib2
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

REPO = Path(__file__).resolve().parent.parent
SOURCES_DIR = REPO / "sources"
NOTO_DIR = Path(r"c:\Users\tyell\antigrav\projects\googe-fonts\ofl\notosans")

STYLES = [
    ("BCSans-Light", 300, False),
    ("BCSans-LightItalic", 300, True),
    ("BCSans-Regular", 400, False),
    ("BCSans-Italic", 400, True),
    ("BCSans-Bold", 700, False),
    ("BCSans-BoldItalic", 700, True),
]
EXTRA_CPS = [0xA7C4, 0xA7C6, 0xA7C7, 0xA7C8]


def add_minus_sign(ufo: ufoLib2.Font, is_italic: bool) -> bool:
    if any(0x2212 in g.unicodes for g in ufo):
        return False
    plus = ufo["plus"]
    px_min, py_min, px_max, py_max = plus.getBounds(ufo)
    y_mid = round((py_min + py_max) / 2.0)

    dash_b = ufo["endash"].getBounds(ufo)
    thickness = dash_b[3] - dash_b[1]
    y0 = round(y_mid - thickness / 2.0)
    y1 = y0 + round(thickness)
    x0 = round(px_min)
    x1 = round(px_max)

    g = ufo.newGlyph("minus")
    g.width = plus.width
    g.unicodes = [0x2212]
    pen = g.getPen()
    if is_italic:
        italic_angle = abs(ufo.info.italicAngle or 12.0)
        shear = math.tan(math.radians(italic_angle))
        dx0 = round((y0 - y_mid) * shear)
        dx1 = round((y1 - y_mid) * shear)
        pen.moveTo((x0 + dx0, y0))
        pen.lineTo((x0 + dx1, y1))
        pen.lineTo((x1 + dx1, y1))
        pen.lineTo((x1 + dx0, y0))
        pen.closePath()
    else:
        pen.moveTo((x0, y0))
        pen.lineTo((x0, y1))
        pen.lineTo((x1, y1))
        pen.lineTo((x1, y0))
        pen.closePath()
    return True


def main() -> None:
    noto_rom_vf = NOTO_DIR / "NotoSans[wdth,wght].ttf"
    noto_itl_vf = NOTO_DIR / "NotoSans-Italic[wdth,wght].ttf"

    for style, weight, is_italic in STYLES:
        ufo_path = SOURCES_DIR / f"{style}.ufo"
        ufo = ufoLib2.Font.open(ufo_path)
        existing_cps = {u for g in ufo for u in g.unicodes}

        added = []
        if add_minus_sign(ufo, is_italic=is_italic):
            added.append("U+2212")

        vf_path = noto_itl_vf if is_italic else noto_rom_vf
        inst = instantiateVariableFont(TTFont(vf_path), {"wdth": 100, "wght": weight})
        inst_cmap = inst.getBestCmap()
        inst_gset = inst.getGlyphSet()

        for cp in EXTRA_CPS:
            if cp in existing_cps:
                continue
            src_gn = inst_cmap[cp]
            dst_gn = f"uni{cp:04X}"
            if dst_gn in ufo:
                dst_gn = f"uni{cp:04X}.noto"
            g = ufo.newGlyph(dst_gn)
            g.width = inst["hmtx"][src_gn][0]
            g.unicodes = [cp]
            rec = DecomposingRecordingPen(inst_gset)
            inst_gset[src_gn].draw(rec)
            rec.replay(g.getPen())
            added.append(f"U+{cp:04X}")

        order = list(ufo.lib.get("public.glyphOrder", []))
        seen = set(order)
        for gn in ufo.keys():
            if gn not in seen:
                order.append(gn)
                seen.add(gn)
        ufo.lib["public.glyphOrder"] = order

        ufo.save(ufo_path, overwrite=True)
        print(f"{style}: added {', '.join(added)} -> total {len(ufo)} glyphs")


if __name__ == "__main__":
    main()

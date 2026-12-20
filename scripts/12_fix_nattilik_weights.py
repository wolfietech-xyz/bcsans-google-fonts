"""Replace the 16 Nattilik UCAS Extended-A glyphs (U+11AB0-U+11ABF) in Regular,
Italic, Bold, and BoldItalic with weight-matched instances from Google's
SIL OFL 1.1 `NotoSansCanadianAboriginal[wght].ttf` (wght=400 for Regular/Italic,
wght=700 for Bold/BoldItalic; 12 deg mid-height shear for Italic/BoldItalic).

Official BCSans-Light (2023_03_14_BCSans-Light_2g.ttf) matches
NotoSansCanadianAboriginal at wght=300 unit-for-unit, so BCSans-Light and
BCSans-LightItalic are left untouched.
"""
import math
from pathlib import Path

import ufoLib2
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

REPO = Path(__file__).resolve().parent.parent
SOURCES_DIR = REPO / "sources"
NOTO_CA_VF = Path(
    r"c:\Users\tyell\antigrav\projects\googe-fonts\ofl\notosanscanadianaboriginal\NotoSansCanadianAboriginal[wght].ttf"
)
NATTILIK_CPS = list(range(0x11AB0, 0x11AC0))

TARGETS = [
    ("BCSans-Regular", 400, 0.0),
    ("BCSans-Italic", 400, 12.0),
    ("BCSans-Bold", 700, 0.0),
    ("BCSans-BoldItalic", 700, 12.0),
]


def main() -> None:
    if not NOTO_CA_VF.exists():
        raise FileNotFoundError(f"NotoSansCanadianAboriginal VF not found: {NOTO_CA_VF}")

    instances = {}
    for w in (400, 700):
        instances[w] = instantiateVariableFont(TTFont(NOTO_CA_VF), {"wght": w})

    for style, weight, shear_deg in TARGETS:
        ufo_path = SOURCES_DIR / f"{style}.ufo"
        ufo = ufoLib2.Font.open(ufo_path)
        cp_to_gn = {u: g.name for g in ufo for u in g.unicodes}

        inst = instances[weight]
        inst_cmap = inst.getBestCmap()
        inst_gset = inst.getGlyphSet()

        shear = math.tan(math.radians(shear_deg)) if shear_deg else 0.0
        # Pivot italic shear around cap mid-height (y=357) matching BCSans-Italic/BoldItalic UCAS
        dx_offset = round(-357.0 * shear) if shear_deg else 0

        updated = 0
        for cp in NATTILIK_CPS:
            dst_gn = cp_to_gn.get(cp, f"u{cp:05X}")
            src_gn = inst_cmap[cp]
            adv = inst["hmtx"][src_gn][0]

            new_g = ufoLib2.objects.Glyph(name=dst_gn, width=adv, unicodes=[cp])
            rec = DecomposingRecordingPen(inst_gset)
            inst_gset[src_gn].draw(rec)
            if shear_deg:
                tpen = TransformPen(new_g.getPen(), (1, 0, shear, 1, dx_offset, 0))
                rec.replay(tpen)
            else:
                rec.replay(new_g.getPen())

            ufo[dst_gn] = new_g
            updated += 1

        ufo.save(ufo_path, overwrite=True)
        print(f"{style}: updated {updated} Nattilik glyphs (wght={weight}, shear={shear_deg} deg)")


if __name__ == "__main__":
    main()

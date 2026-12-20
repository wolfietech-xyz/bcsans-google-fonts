"""Restore official BC Sans 2.0 `2g` style parity on the `bcsans-2.0-fixes` branch
without modifying any official BC Sans 2.0 vertical metrics, OS/2 flags, name records,
existing outlines, composites, or TrueType hinting bytecode.

Restorations:
  1. 443 missing Cyrillic codepoints into LightItalic, Regular, Italic, Bold, BoldItalic
     from exact parent Noto Sans v2.000 (v2017-09-19-phase3-second, matching weight & italic).
  2. 16 Nattilik UCAS Extended-A codepoints (U+11AB0-U+11ABF) aligned across all 6 styles
     using weight-matched SIL OFL 1.1 NotoSansCanadianAboriginal (wght=400 for Regular/Italic,
     wght=700 for Bold/BoldItalic, 12 deg mid-height shear for Italic/BoldItalic; Light left
     untouched and LightItalic receives its 1 missing codepoint from Light slanted 12 deg).
"""
import math
import urllib.request
from pathlib import Path

import ufoLib2
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

REPO = Path(__file__).resolve().parent.parent
SOURCES_DIR = REPO / "sources"
NOTO_CACHE = REPO / "build" / "noto_v2000"
NOTO_URL_BASE = "https://raw.githubusercontent.com/notofonts/noto-fonts/v2017-09-19-phase3-second/hinted"
NOTO_CA_VF = Path(
    r"c:\Users\tyell\antigrav\projects\googe-fonts\ofl\notosanscanadianaboriginal\NotoSansCanadianAboriginal[wght].ttf"
)

STYLES = [
    ("BCSans-Light", 300, False),
    ("BCSans-LightItalic", 300, True),
    ("BCSans-Regular", 400, False),
    ("BCSans-Italic", 400, True),
    ("BCSans-Bold", 700, False),
    ("BCSans-BoldItalic", 700, True),
]
NATTILIK_CPS = list(range(0x11AB0, 0x11AC0))


def get_noto_ttf(style: str) -> Path:
    NOTO_CACHE.mkdir(parents=True, exist_ok=True)
    noto_name = style.replace("BCSans-", "NotoSans-") + ".ttf"
    scratch_copy = Path(
        r"C:\Users\tyell\.gemini\antigravity\brain\f7da7996-f47e-4db1-a59f-46b60bbf9316\scratch\noto_v2000"
    ) / noto_name
    local = NOTO_CACHE / noto_name
    if not local.exists():
        if scratch_copy.exists():
            local.write_bytes(scratch_copy.read_bytes())
        else:
            url = f"{NOTO_URL_BASE}/{noto_name}"
            print(f"  Downloading {url} ...")
            req = urllib.request.Request(url, headers={"User-Agent": "bcsans-google-fonts-tool"})
            local.write_bytes(urllib.request.urlopen(req, timeout=30).read())
    return local


def copy_tt_glyph(tt: TTFont, src_gn: str, ufo: ufoLib2.Font, dst_gn: str, unicodes: list[int], shear_deg: float = 0.0, pivot_y: float = 0.0) -> None:
    gset = tt.getGlyphSet()
    g = ufo.newGlyph(dst_gn)
    g.width = tt["hmtx"][src_gn][0]
    g.unicodes = unicodes
    rec = DecomposingRecordingPen(gset)
    gset[src_gn].draw(rec)
    if shear_deg:
        shear = math.tan(math.radians(shear_deg))
        dx = round(-pivot_y * shear) if pivot_y else 0
        rec.replay(TransformPen(g.getPen(), (1, 0, shear, 1, dx, 0)))
    else:
        rec.replay(g.getPen())


def copy_ufo_glyph(src_ufo: ufoLib2.Font, dst_ufo: ufoLib2.Font, gname: str, shear_deg: float = 0.0) -> None:
    src_g = src_ufo[gname]
    dst_g = dst_ufo.newGlyph(gname)
    dst_g.width = src_g.width
    dst_g.unicodes = list(src_g.unicodes)
    if shear_deg:
        shear = math.tan(math.radians(shear_deg))
        src_g.draw(TransformPen(dst_g.getPen(), (1, 0, shear, 1, 0, 0)))
    else:
        src_g.draw(dst_g.getPen())


def main() -> None:
    light_ufo = ufoLib2.Font.open(SOURCES_DIR / "BCSans-Light.ufo")
    reg_ufo = ufoLib2.Font.open(SOURCES_DIR / "BCSans-Regular.ufo")

    light_cp_to_gn = {u: g.name for g in light_ufo for u in g.unicodes}
    reg_cps = {u for g in reg_ufo for u in g.unicodes}
    cyr_cps = sorted(cp for cp in (set(light_cp_to_gn) - reg_cps) if cp < 0x11AB0)

    noto_ca_instances = {
        400: instantiateVariableFont(TTFont(NOTO_CA_VF), {"wght": 400}),
        700: instantiateVariableFont(TTFont(NOTO_CA_VF), {"wght": 700}),
    }

    for style, weight, is_italic in STYLES:
        if style == "BCSans-Light":
            continue
        ufo_path = SOURCES_DIR / f"{style}.ufo"
        ufo = ufoLib2.Font.open(ufo_path)
        existing_cps = {u for g in ufo for u in g.unicodes}

        # 1. Restore missing Cyrillic from matching Noto Sans v2.000 style
        missing_cyr = [cp for cp in cyr_cps if cp not in existing_cps]
        if missing_cyr:
            noto_tt = TTFont(get_noto_ttf(style))
            noto_cmap = noto_tt.getBestCmap()
            for cp in missing_cyr:
                src_gn = noto_cmap[cp]
                dst_gn = light_cp_to_gn[cp]
                if dst_gn in ufo:
                    dst_gn = f"uni{cp:04X}.cyr"
                copy_tt_glyph(noto_tt, src_gn, ufo, dst_gn, [cp])

        # 2. Restore missing Nattilik UCAS Extended-A (weight-matched)
        added_nat = 0
        for cp in NATTILIK_CPS:
            if cp in existing_cps:
                continue
            dst_gn = light_cp_to_gn[cp]
            if weight == 300:
                copy_ufo_glyph(light_ufo, ufo, dst_gn, shear_deg=12.0 if is_italic else 0.0)
            else:
                inst = noto_ca_instances[weight]
                src_gn = inst.getBestCmap()[cp]
                copy_tt_glyph(
                    inst,
                    src_gn,
                    ufo,
                    dst_gn,
                    [cp],
                    shear_deg=12.0 if is_italic else 0.0,
                    pivot_y=357.0 if is_italic else 0.0,
                )
            added_nat += 1

        # Sync public.glyphOrder
        order = list(ufo.lib.get("public.glyphOrder", []))
        seen = set(order)
        for gn in ufo.keys():
            if gn not in seen:
                order.append(gn)
                seen.add(gn)
        ufo.lib["public.glyphOrder"] = order

        ufo.save(ufo_path, overwrite=True)
        print(f"{style}: +{len(missing_cyr)} Cyrillic, +{added_nat} Nattilik -> total {len(ufo)} glyphs")


if __name__ == "__main__":
    main()

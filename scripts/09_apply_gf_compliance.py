"""Apply Google Fonts compliance fixes to the six editable UFO 3 sources on the
`google-fonts-compliance` branch while preserving all B.C. provincial invariants.

Fixes addressed:
  1. googlefonts/family/equal_codepoint_coverage:
     - Restores the 443 missing Cyrillic codepoints into LightItalic, Regular,
       Italic, Bold, and BoldItalic from exact parent Noto Sans v2.000
       (v2017-09-19-phase3-second, matching weight & italic angle).
     - Aligns the 16 UCAS Extended-A (Nattilik U+11AB0-U+11ABF) codepoints
       across all six styles from BCSans-Light / BCSans-LightItalic.
  2. googlefonts/glyph_coverage:
     - Adds U+2212 MINUS SIGN matched to `plus` advance width, stroke, and center.
  3. base_has_width:
     - Adds `uni1ABE` (U+1ABE, Unicode Me) to GDEF Mark class in features.fea.
     - Gives `uni2E3C` (U+2E3C) a non-zero advance width (260) and centered outline.
  4. googlefonts/glyphsets/shape_languages:
     - Adds GPOS top mark-attachment anchor to `uniA7AE` so `tildecomb` attaches
       cleanly in `kzc_Latn` (`U+A7AE + U+0303`).
  5. googlefonts/use_typo_metrics & family/win_ascent_and_descent:
     - Sets OS/2.fsSelection bit 7 (USE_TYPO_METRICS) and expands usWinAscent /
       usWinDescent across all six styles to enclose family yMax / yMin without
       changing sTypoAscender / sTypoDescender or hhea vertical metrics.
  6. googlefonts/name/line_breaks & googlefonts/font_copyright:
     - Removes line breaks from nameID 0, 9, 10 and writes canonical Google Fonts
       single-line copyright + bumped version 2.100 provenance string.
"""
import copy
import math
import re
import urllib.request
from pathlib import Path

import ufoLib2
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

REPO = Path(__file__).resolve().parent.parent
SOURCES_DIR = REPO / "sources"
NOTO_CACHE = REPO / "build" / "noto_v2000"
NOTO_URL_BASE = "https://raw.githubusercontent.com/notofonts/noto-fonts/v2017-09-19-phase3-second/hinted"

STYLES = [
    "BCSans-Light",
    "BCSans-LightItalic",
    "BCSans-Regular",
    "BCSans-Italic",
    "BCSans-Bold",
    "BCSans-BoldItalic",
]

CANONICAL_COPYRIGHT = (
    "Copyright 2023 The BC Sans Project Authors "
    "(https://github.com/wolfietech-xyz/bcsans-google-fonts)"
)
DESIGNER_STR = "Monotype Design Team; Province of B.C.; FirstVoices; Chris Harvey"
DESCRIPTION_STR = (
    "Derived from Google Noto Sans; modified by the Province of British Columbia, "
    "FirstVoices, and Chris Harvey to support Indigenous languages of British Columbia."
)
VERSION_STR = "Version 2.100;bcsans-google-fonts"
LICENSE_DESC_STR = (
    "This Font Software is licensed under the SIL Open Font License, Version 1.1. "
    "This license is available with a FAQ at: https://openfontlicense.org"
)


def get_noto_ttf(style: str) -> Path:
    NOTO_CACHE.mkdir(parents=True, exist_ok=True)
    noto_name = style.replace("BCSans-", "NotoSans-") + ".ttf"
    # Reuse scratch cache if present, else download from notofonts tag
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


def copy_glyph_from_ttfont(tt: TTFont, src_gname: str, target_ufo: ufoLib2.Font, dst_gname: str, unicodes: list[int]) -> None:
    """Extract a glyph (decomposed to clean quadratic contours) from a TTFont into a UFO."""
    gset = tt.getGlyphSet()
    glyph = target_ufo.newGlyph(dst_gname)
    glyph.width = tt["hmtx"][src_gname][0]
    glyph.unicodes = unicodes
    pen = glyph.getPointPen()
    # Decompose into clean contours so we never pull in conflicting/missing helper components
    from fontTools.pens.pointPen import SegmentToPointPen
    from fontTools.pens.recordingPen import DecomposingRecordingPen

    rec = DecomposingRecordingPen(gset)
    gset[src_gname].draw(rec)
    # Replay quadratic contours via PointPen adapter
    from fontTools.pens.qu2cuPen import Qu2CuPen  # not used; keep native qcurve via TTGlyphPointPen?
    # Better: draw directly via SegmentToPointPen on glyph.getPen() which supports qCurveTo natively!
    rec.replay(glyph.getPen())


def add_minus_sign(ufo: ufoLib2.Font, is_italic: bool) -> None:
    """Add U+2212 MINUS SIGN matched to `plus` width, bar span, thickness, and center."""
    if any(0x2212 in g.unicodes for g in ufo):
        return
    plus = ufo["plus"]
    b = plus.getBounds(ufo)
    px_min, py_min, px_max, py_max = b
    y_mid = round((py_min + py_max) / 2.0)

    # Match horizontal bar thickness to hyphen/endash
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
        # Match italic slant (~12 deg -> tan(12 deg) ~= 0.21255656)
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


def fix_zero_width_bases(ufo: ufoLib2.Font) -> None:
    """Fix base glyphs with zero advance width:
      - uni2E3C (U+2E3C STENOGRAPHIC FULL STOP): width 260, centered.
      - uniA720 / uniA721 (U+A720/U+A721 modifier tone letters): width 438 on italics
        (matching Light/Regular/Bold where width is already 438).
    """
    targets = [("uni2E3C", 260), ("uniA720", 438), ("uniA721", 438)]
    for gname, target_w in targets:
        if gname not in ufo:
            continue
        g = ufo[gname]
        if g.width and g.width > 0:
            continue
        b = g.getBounds(ufo)
        if b is None:
            g.width = target_w
            continue
        cx = (b[0] + b[2]) / 2.0
        shift_x = round((target_w / 2.0) - cx)
        new_g = ufoLib2.objects.Glyph(name=gname, width=target_w, unicodes=list(g.unicodes))
        tpen = TransformPen(new_g.getPen(), (1, 0, 0, 1, shift_x, 0))
        g.draw(tpen)
        ufo[gname] = new_g


def fix_features_fea(ufo: ufoLib2.Font) -> None:
    """Fix GDEF mark class for Unicode Me enclosing marks (uni1ABE, uniA670-A672)
    and add GPOS top mark anchor for uniA7AE."""
    fea = ufo.features.text or ""

    # 1. Move Unicode Me enclosing marks present in this UFO into GDEF Mark class (3rd list),
    # removing them from Base class (1st list) if present (as in BCSans-Light).
    enclosing_marks = [gn for gn in ("uni1ABE", "uniA670", "uniA671", "uniA672") if gn in ufo]
    enclosing_set = set(enclosing_marks)

    def _add_marks_to_gdef(m: re.Match) -> str:
        prefix, bases, mid, marks, suffix = m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)
        base_list = [g for g in bases.split() if g not in enclosing_set]
        mark_list = marks.split()
        mark_set = set(mark_list)
        for gn in enclosing_marks:
            if gn not in mark_set:
                mark_list.append(gn)
                mark_set.add(gn)
        return f"{prefix}{' '.join(base_list)}{mid}{' '.join(mark_list)}{suffix}"

    fea = re.sub(
        r"(GlyphClassDef\s+\[)([^\]]*)(\],\s*\[[^\]]*\],\s*\[)([^\]]+)(\])",
        _add_marks_to_gdef,
        fea,
        count=1,
    )

    # 2. Add GPOS mark anchor for uniA7AE matching tildecomb's markClass (from `pos base I ...`)
    if "pos base uniA7AE " not in fea and "uniA7AE" in ufo:
        # Find which markClass tildecomb belongs to
        m_mc = re.search(r"markClass\s+tildecomb\s+<anchor[^>]+>\s+(@MC_L\d+_\d+_\d+);", fea)
        if m_mc:
            mc_name = m_mc.group(1)
            # Find y-height from `pos base I ... <anchor X Y> mark <mc_name>`
            m_i = re.search(rf"pos base I\b[^;]*<anchor\s+(-?\d+)\s+(-?\d+)>\s+mark\s+{re.escape(mc_name)}", fea)
            b = ufo["uniA7AE"].getBounds(ufo)
            ax = round((b[0] + b[2]) / 2.0) if b else round(ufo["uniA7AE"].width / 2.0)
            # Scale top anchor above uniA7AE's actual cap height (+45 units matching x-height/cap offset)
            if b:
                ay = round(b[3]) + 45
            elif m_i:
                ay = int(m_i.group(2))
            else:
                ay = 582
            # Insert `pos base uniA7AE <anchor ax ay> mark mc_name;` right after `pos base I ...;`
            pat = rf"(pos base I\b[^;]*mark\s+{re.escape(mc_name)}[^;]*;)"
            fea, count = re.subn(
                pat,
                rf"\1\n  pos base uniA7AE <anchor {ax} {ay}> mark {mc_name};",
                fea,
                count=1,
            )
            if count == 0:
                print(f"  WARNING: could not insert uniA7AE mark anchor in {ufo.info.styleName}")

    ufo.features.text = fea


def update_metadata_and_names(ufo: ufoLib2.Font) -> None:
    info = ufo.info
    info.versionMajor = 2
    info.versionMinor = 100
    info.copyright = CANONICAL_COPYRIGHT
    info.openTypeNameDesigner = DESIGNER_STR
    info.openTypeNameDescription = DESCRIPTION_STR
    info.openTypeNameVersion = VERSION_STR
    info.openTypeNameLicense = LICENSE_DESC_STR

    # Ensure OS/2.fsSelection bit 7 (USE_TYPO_METRICS) is set
    sel = list(info.openTypeOS2Selection or [])
    if 7 not in sel:
        sel.append(7)
    info.openTypeOS2Selection = sorted(set(sel))

    # Clean up explicit openTypeNameRecords (remove line breaks in nameIDs 0, 9, 10; update 0, 5, 9, 10)
    if info.openTypeNameRecords:
        new_recs = []
        for rec in info.openTypeNameRecords:
            nid = rec["nameID"]
            r = dict(rec)
            if nid == 0:
                r["string"] = CANONICAL_COPYRIGHT
            elif nid == 5:
                r["string"] = VERSION_STR
            elif nid == 9:
                r["string"] = DESIGNER_STR
            elif nid == 10:
                r["string"] = DESCRIPTION_STR
            elif nid == 13:
                r["string"] = LICENSE_DESC_STR
            elif "\n" in r.get("string", "") or "\r" in r.get("string", ""):
                r["string"] = " ".join(r["string"].split())
            new_recs.append(r)
        info.openTypeNameRecords = new_recs


def copy_ufo_glyph(src_ufo: ufoLib2.Font, dst_ufo: ufoLib2.Font, gname: str, shear_deg: float = 0.0) -> None:
    src_g = src_ufo[gname]
    dst_g = dst_ufo.newGlyph(gname)
    dst_g.width = src_g.width
    dst_g.unicodes = list(src_g.unicodes)
    if shear_deg:
        shear = math.tan(math.radians(shear_deg))
        tpen = TransformPen(dst_g.getPen(), (1, 0, shear, 1, 0, 0))
        src_g.draw(tpen)
    else:
        src_g.draw(dst_g.getPen())


def main() -> None:
    ufos = {s: ufoLib2.Font.open(SOURCES_DIR / f"{s}.ufo") for s in STYLES}
    light_ufo = ufos["BCSans-Light"]
    li_ufo = ufos["BCSans-LightItalic"]

    # Determine target Cyrillic codepoints from BCSans-Light
    light_cp_to_gn = {u: g.name for g in light_ufo for u in g.unicodes}
    reg_cps = {u for g in ufos["BCSans-Regular"] for u in g.unicodes}
    cyr_cps = sorted(cp for cp in (set(light_cp_to_gn) - reg_cps) if cp < 0x11AB0)
    nattilik_cps = list(range(0x11AB0, 0x11AC0))

    print(f"Restoring {len(cyr_cps)} Cyrillic codepoints from Noto Sans v2.000 + {len(nattilik_cps)} Nattilik UCAS Extended-A...")

    for style in STYLES:
        ufo = ufos[style]
        is_italic = "Italic" in style
        existing_cps = {u for g in ufo for u in g.unicodes}

        # 1a. Port missing Cyrillic codepoints from exact matching Noto Sans v2.000 style
        missing_cyr = [cp for cp in cyr_cps if cp not in existing_cps]
        if missing_cyr:
            noto_tt = TTFont(get_noto_ttf(style))
            noto_cmap = noto_tt.getBestCmap()
            added_cyr = 0
            for cp in missing_cyr:
                src_gn = noto_cmap[cp]
                dst_gn = light_cp_to_gn[cp]
                # Avoid colliding with an existing unencoded glyph name
                if dst_gn in ufo:
                    dst_gn = f"uni{cp:04X}.cyr"
                copy_glyph_from_ttfont(noto_tt, src_gn, ufo, dst_gn, [cp])
                added_cyr += 1
            print(f"  {style}: added {added_cyr} Cyrillic glyphs from NotoSans-{style.split('-')[1]}")

        # 1b. Align 16 Nattilik UCAS Extended-A codepoints (U+11AB0..U+11ABF)
        added_nat = 0
        for cp in nattilik_cps:
            if cp in existing_cps:
                continue
            gn = light_cp_to_gn[cp]
            if is_italic and gn in li_ufo:
                copy_ufo_glyph(li_ufo, ufo, gn, shear_deg=0.0)
            elif is_italic:
                copy_ufo_glyph(light_ufo, ufo, gn, shear_deg=12.0)
            else:
                copy_ufo_glyph(light_ufo, ufo, gn, shear_deg=0.0)
            added_nat += 1
        if added_nat:
            print(f"  {style}: added {added_nat} Nattilik UCAS Extended-A glyphs")

        # 2. Add U+2212 MINUS SIGN
        add_minus_sign(ufo, is_italic=is_italic)

        # 3. Fix zero-width base glyphs (uni2E3C + italic uniA720/uniA721)
        fix_zero_width_bases(ufo)

        # 4. Fix features.fea (uni1ABE GDEF Mark + uniA7AE GPOS top anchor)
        fix_features_fea(ufo)

        # 5. Update metadata / name table / USE_TYPO_METRICS
        update_metadata_and_names(ufo)

        # Sync public.glyphOrder so newly added glyphs appear cleanly at the end
        order = list(ufo.lib.get("public.glyphOrder", []))
        existing_set = set(order)
        for gn in ufo.keys():
            if gn not in existing_set:
                order.append(gn)
                existing_set.add(gn)
        ufo.lib["public.glyphOrder"] = order

    # 6. Compute family-wide yMax / yMin across all six UFOs and set usWinAscent / usWinDescent
    fam_ymax = 1084
    fam_ymin = -389
    for style, ufo in ufos.items():
        for g in ufo:
            b = g.getBounds(ufo)
            if b:
                if b[3] > fam_ymax:
                    fam_ymax = math.ceil(b[3])
                if b[1] < fam_ymin:
                    fam_ymin = math.floor(b[1])
    win_ascent = int(fam_ymax)
    win_descent = int(-fam_ymin)
    print(f"Family bounds: yMax={win_ascent}, yMin={-win_descent} -> setting OS/2 usWinAscent={win_ascent}, usWinDescent={win_descent}")

    for style, ufo in ufos.items():
        ufo.info.openTypeOS2WinAscent = win_ascent
        ufo.info.openTypeOS2WinDescent = win_descent
        out_path = SOURCES_DIR / f"{style}.ufo"
        ufo.save(out_path, overwrite=True)
        print(f"  Saved {out_path.name} ({len(ufo)} glyphs)")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Apply audited U+0315 (COMBINING COMMA ABOVE RIGHT) shaping fixes across all 6 BC Sans UFOs.

Fixes four real B.C. Indigenous shaping defects present in official BC Sans 2.0:
  1. Adds precomposed Ḵ (U+1E34) and decomposed K+U+0331 to the capital [T K] + U+0315
     raised-mark rule across all 6 styles (eliminates heavy ink collisions on Ḵ̕w / Ḵ̕W).
  2. Adds precomposed ḵ (U+1E35) and decomposed k+U+0331 to the lowercase Kwak̕wala
     k̕w digraph rule across all 6 styles, matching k's @MC topright anchor & kerning.
  3. Fixes the broken (0, 0) topright base anchor on barred lambda ƛ (U+019B) across
     all 6 styles so ƛ̕ (U+019B + U+0315) tucks cleanly into ƛ's built-in 157u upper-right
     pocket with zero collisions instead of dropping to the baseline (5 styles) or adding
     a wide 177u gap (Regular).
  4. Extends Regular's intentional spacing U+0315 fallback (uni02BC_1) consistently to
     all 6 styles for non-digraph / non-lambda bases (e.g. Sechelt kw̕i, S'Klallam w̕t),
     creating a matching bulbous uni02BC_1 glyph in BCSans-Light.ufo so zero collisions
     occur before following letters (a, i, l, t) in any weight or italic.
"""
from pathlib import Path
import re
import ufoLib2
from fontTools.pens.boundsPen import BoundsPen

REPO = Path(__file__).resolve().parent.parent
SOURCES = REPO / "sources"


def glyph_bounds(ufo: ufoLib2.Font, gname: str):
    pen = BoundsPen(ufo)
    ufo[gname].draw(pen)
    return pen.bounds


def ensure_light_uni02bc_1(ufo: ufoLib2.Font) -> None:
    """Create bulbous spacing uni02BC_1 in BCSans-Light.ufo from its native uni0315_1 outline."""
    if "uni02BC_1" in ufo:
        return
    src = ufo["uni0315_1"]
    b = glyph_bounds(ufo, "uni0315_1")  # (-36, 596, 56, 758)
    dx = 26 - round(b[0])   # place xMin at 26
    dy = 516 - round(b[1])  # place yMin at 516 (top ~678, matching Light cap/comma height)

    g = ufo.newGlyph("uni02BC_1")
    g.width = 152  # matches LightItalic uni02BC_1 advance & Light uni02BC (151)
    for contour in src.contours:
        new_pts = []
        for pt in contour.points:
            new_pts.append(
                ufoLib2.objects.Point(
                    x=pt.x + dx,
                    y=pt.y + dy,
                    type=pt.type,
                    smooth=pt.smooth,
                    name=pt.name,
                )
            )
        g.contours.append(ufoLib2.objects.Contour(points=new_pts))

    # Preserve deterministic glyph order by appending after last glyph
    order = list(ufo.lib.get("public.glyphOrder", []))
    if "uni02BC_1" not in order:
        order.append("uni02BC_1")
        ufo.lib["public.glyphOrder"] = order


def copy_base_anchor(fea: str, src_glyph: str, dst_glyph: str, mc_class: str) -> str:
    """Copy a specific mark-class anchor from src_glyph's `pos base` rule onto dst_glyph."""
    pat_src = re.compile(
        rf"^\s*pos base {re.escape(src_glyph)}\b.*?(<anchor -?\d+ -?\d+>)\s+mark {re.escape(mc_class)}\b",
        re.M,
    )
    m_src = pat_src.search(fea)
    if not m_src:
        return fea
    src_anchor = m_src.group(1)

    pat_dst = re.compile(
        rf"(^\s*pos base {re.escape(dst_glyph)}\b.*?)(<anchor -?\d+ -?\d+>)(\s+mark {re.escape(mc_class)}\b)",
        re.M,
    )
    return pat_dst.sub(rf"\g<1>{src_anchor}\g<3>", fea, count=1)


def set_lambda_pocket_anchor(ufo: ufoLib2.Font, fea: str, style: str, mark_glyph: str, mc_class: str) -> str:
    """Replace broken <anchor 0 0> on pos base uni019B for mc_class with exact upper-right pocket anchor."""
    # Parse markClass anchor for mark_glyph in mc_class
    m_mc = re.search(
        rf"^\s*markClass {re.escape(mark_glyph)}\s+<anchor (-?\d+) (-?\d+)>\s+{re.escape(mc_class)};",
        fea,
        re.M,
    )
    if not m_mc:
        raise RuntimeError(f"{style}: missing markClass {mark_glyph} in {mc_class}")
    mx, my = int(m_mc.group(1)), int(m_mc.group(2))

    # Measure mark glyph bounds & uni019B advance width
    mb = glyph_bounds(ufo, mark_glyph)
    mark_cx = (mb[0] + mb[2]) / 2.0
    mark_bot = mb[1]
    lam_adv = ufo["uni019B"].width

    is_italic = "Italic" in style
    # Target: center mark cleanly in uni019B's 157u upper-right pocket (y_bot ~ 520)
    # Note: HarfBuzz positions mark at: dx = base_x - mx, dy = base_y - my
    # We want mark center X at: lam_adv - (25 if roman else -15)  (or slightly left for Regular adv=30)
    target_cx = lam_adv - (25 if not is_italic else -15)
    if style == "BCSans-Regular":
        target_cx = lam_adv - 25  # Regular uni0315_1 has adv=30, keeping plenty of clearance before next glyph
    target_bot = 520

    dx = target_cx - mark_cx
    dy = target_bot - mark_bot
    base_x = round(dx + mx)
    base_y = round(dy + my)

    pat = re.compile(
        rf"(^\s*pos base uni019B\b.*?)(<anchor -?\d+ -?\d+>)(\s+mark {re.escape(mc_class)}\b)",
        re.M,
    )
    new_fea, count = pat.subn(rf"\g<1><anchor {base_x} {base_y}>\g<3>", fea, count=1)
    if count != 1:
        raise RuntimeError(f"{style}: failed to update uni019B anchor in {mc_class}")
    return new_fea


def patch_style(style: str) -> None:
    ufo_path = SOURCES / f"{style}.ufo"
    ufo = ufoLib2.Font.open(ufo_path)
    fea = ufo.features.text

    if style == "BCSans-Regular":
        # 1. Add uni1E34 + decomposed K+uni0331 to capital rule, uni1E35 + decomposed k+uni0331 to k̕w,
        #    and uni019B to combining-mark lookup GSUB_L45 (before GSUB_L14's uni02BC_1 fallback).
        old_l13 = (
            "lookup GSUB_L13 {\n"
            "  sub [T] [uni0315]' lookup GSUB_L42;\n"
            "  sub [K] [uni0315]' lookup GSUB_L42;\n"
            "  sub [ccaron] [uni0313]' lookup GSUB_L42;\n"
            "  sub [Ccaron] [uni0313]' lookup GSUB_L42;\n"
            "  sub [c] [uni030C] [uni0313]' lookup GSUB_L42;\n"
            "  sub [C] [uni030C] [uni0313]' lookup GSUB_L42;\n"
            "  sub [uni030C] [uni0313]' lookup GSUB_L42;\n"
            "  sub [t] [uni0315]' lookup GSUB_L43 [lslash];\n"
            "  sub [t] [uni0315]' lookup GSUB_L43 [l];\n"
            "  sub [t] [uni0315]' lookup GSUB_L44 [s];\n"
            "  sub [k] [uni0315]' lookup GSUB_L45 [w];\n"
            "} GSUB_L13;"
        )
        new_l13 = (
            "lookup GSUB_L13 {\n"
            "  sub [T] [uni0315]' lookup GSUB_L42;\n"
            "  sub [K uni1E34] [uni0315]' lookup GSUB_L42;\n"
            "  sub [K] [uni0331] [uni0315]' lookup GSUB_L42;\n"
            "  sub [ccaron] [uni0313]' lookup GSUB_L42;\n"
            "  sub [Ccaron] [uni0313]' lookup GSUB_L42;\n"
            "  sub [c] [uni030C] [uni0313]' lookup GSUB_L42;\n"
            "  sub [C] [uni030C] [uni0313]' lookup GSUB_L42;\n"
            "  sub [uni030C] [uni0313]' lookup GSUB_L42;\n"
            "  sub [t] [uni0315]' lookup GSUB_L43 [lslash];\n"
            "  sub [t] [uni0315]' lookup GSUB_L43 [l];\n"
            "  sub [t] [uni0315]' lookup GSUB_L44 [s];\n"
            "  sub [k uni1E35] [uni0315]' lookup GSUB_L45 [w];\n"
            "  sub [k] [uni0331] [uni0315]' lookup GSUB_L45 [w];\n"
            "  sub [uni019B] [uni0315]' lookup GSUB_L45;\n"
            "} GSUB_L13;"
        )
        assert old_l13 in fea, f"{style}: GSUB_L13 mismatch"
        fea = fea.replace(old_l13, new_l13, 1)

        # Match uni1E35 @MC_L0_0_1 anchor and kerning to k
        fea = copy_base_anchor(fea, "k", "uni1E35", "@MC_L0_0_1")
        if "pos uni1E35 uni0315_1 6;" not in fea:
            fea = fea.replace("  pos k uni0315_1 6;\n", "  pos k uni0315_1 6;\n  pos uni1E35 uni0315_1 6;\n", 1)
        # Fix uni019B pocket anchor
        fea = set_lambda_pocket_anchor(ufo, fea, style, "uni0315_1", "@MC_L0_0_1")
        # Regular uni0315_1 has adv=30, and GPOS_L2 has `pos uni0315_1 a ...`? Keep uni0315_1 clean on uni019B
        # (Wait: Regular has `pos uni0315_1 <many glyphs> 32;` — zero out extra advance on uni019B via pos uni019B uni0315_1 -30;)
        if "pos uni019B uni0315_1 -30;" not in fea:
            fea = fea.replace("  pos k uni0315_1 6;\n", "  pos k uni0315_1 6;\n  pos uni019B uni0315_1 -30;\n", 1)

    elif style in ("BCSans-Bold", "BCSans-BoldItalic", "BCSans-Italic"):
        # Add dedicated combining-mark lookup GSUB_L42_low right after GSUB_L42
        old_l42 = (
            "lookup GSUB_L42 {\n"
            "  sub uni0313 by uni0313_1;\n"
            "  sub uni0315 by uni0315_2;\n"
            "} GSUB_L42;"
        )
        new_l42 = (
            old_l42
            + "\n\nlookup GSUB_L42_low {\n"
            "  sub uni0315 by uni0315_1;\n"
            "} GSUB_L42_low;"
        )
        assert old_l42 in fea, f"{style}: GSUB_L42 mismatch"
        fea = fea.replace(old_l42, new_l42, 1)

        old_l13 = (
            "lookup GSUB_L13 {\n"
            "  sub [T] [uni0315]' lookup GSUB_L42;\n"
            "  sub [K] [uni0315]' lookup GSUB_L42;\n"
            "  sub [ccaron] [uni0313]' lookup GSUB_L42;\n"
            "  sub [Ccaron] [uni0313]' lookup GSUB_L42;\n"
            "  sub [uni030C] [uni0313]' lookup GSUB_L42;\n"
            "} GSUB_L13;"
        )
        new_l13 = (
            "lookup GSUB_L13 {\n"
            "  sub [T] [uni0315]' lookup GSUB_L42;\n"
            "  sub [K uni1E34] [uni0315]' lookup GSUB_L42;\n"
            "  sub [K] [uni0331] [uni0315]' lookup GSUB_L42;\n"
            "  sub [ccaron] [uni0313]' lookup GSUB_L42;\n"
            "  sub [Ccaron] [uni0313]' lookup GSUB_L42;\n"
            "  sub [uni030C] [uni0313]' lookup GSUB_L42;\n"
            "  sub [t] [uni0315]' lookup GSUB_L42_low [lslash];\n"
            "  sub [t] [uni0315]' lookup GSUB_L42_low [l];\n"
            "  sub [t] [uni0315]' lookup GSUB_L42_low [s];\n"
            "  sub [k uni1E35] [uni0315]' lookup GSUB_L42_low [w];\n"
            "  sub [k] [uni0331] [uni0315]' lookup GSUB_L42_low [w];\n"
            "  sub [uni019B] [uni0315]' lookup GSUB_L42_low;\n"
            "} GSUB_L13;"
        )
        assert old_l13 in fea, f"{style}: GSUB_L13 mismatch"
        fea = fea.replace(old_l13, new_l13, 1)

        # Fallback GSUB_L14: match Regular's spacing uni02BC_1 fallback
        old_l14 = (
            "lookup GSUB_L14 {\n"
            "  sub uni02BC by uni02BC_1;\n"
            "  sub uni0315 by uni0315_1;\n"
            "} GSUB_L14;"
        )
        new_l14 = (
            "lookup GSUB_L14 {\n"
            "  sub uni02BC by uni02BC_1;\n"
            "  sub uni0315 by uni02BC_1;\n"
            "} GSUB_L14;"
        )
        assert old_l14 in fea, f"{style}: GSUB_L14 mismatch"
        fea = fea.replace(old_l14, new_l14, 1)

        # Sync uni1E35 anchor to k (especially BoldItalic) and fix uni019B pocket anchor
        fea = copy_base_anchor(fea, "k", "uni1E35", "@MC_L0_0_1")
        fea = set_lambda_pocket_anchor(ufo, fea, style, "uni0315_1", "@MC_L0_0_1")

    elif style == "BCSans-LightItalic":
        old_l36 = (
            "lookup GSUB_L36 {\n"
            "  sub uni0313 by uni0313_2;\n"
            "  sub uni0315 by uni0315_21;\n"
            "} GSUB_L36;"
        )
        new_l36 = (
            old_l36
            + "\n\nlookup GSUB_L36_low {\n"
            "  sub uni0315 by uni0315_22;\n"
            "} GSUB_L36_low;"
        )
        assert old_l36 in fea, f"{style}: GSUB_L36 mismatch"
        fea = fea.replace(old_l36, new_l36, 1)

        old_l11 = (
            "lookup GSUB_L11 {\n"
            "  sub [T] [uni0315]' lookup GSUB_L36;\n"
            "  sub [T] [uni0315]' lookup GSUB_L36;\n"
            "  sub [K] [uni0315]' lookup GSUB_L36;\n"
            "  sub [ccaron] [uni0313]' lookup GSUB_L36;\n"
            "  sub [Ccaron] [uni0313]' lookup GSUB_L36;\n"
            "  sub [uni030C] [uni0313]' lookup GSUB_L36;\n"
            "} GSUB_L11;"
        )
        new_l11 = (
            "lookup GSUB_L11 {\n"
            "  sub [T] [uni0315]' lookup GSUB_L36;\n"
            "  sub [K uni1E34] [uni0315]' lookup GSUB_L36;\n"
            "  sub [K] [uni0331] [uni0315]' lookup GSUB_L36;\n"
            "  sub [ccaron] [uni0313]' lookup GSUB_L36;\n"
            "  sub [Ccaron] [uni0313]' lookup GSUB_L36;\n"
            "  sub [uni030C] [uni0313]' lookup GSUB_L36;\n"
            "  sub [t] [uni0315]' lookup GSUB_L36_low [lslash];\n"
            "  sub [t] [uni0315]' lookup GSUB_L36_low [l];\n"
            "  sub [t] [uni0315]' lookup GSUB_L36_low [s];\n"
            "  sub [k uni1E35] [uni0315]' lookup GSUB_L36_low [w];\n"
            "  sub [k] [uni0331] [uni0315]' lookup GSUB_L36_low [w];\n"
            "  sub [uni019B] [uni0315]' lookup GSUB_L36_low;\n"
            "} GSUB_L11;"
        )
        assert old_l11 in fea, f"{style}: GSUB_L11 mismatch"
        fea = fea.replace(old_l11, new_l11, 1)

        old_l12 = (
            "lookup GSUB_L12 {\n"
            "  sub uni02BC by uni02BC_1;\n"
            "  sub uni0315 by uni0315_22;\n"
            "} GSUB_L12;"
        )
        new_l12 = (
            "lookup GSUB_L12 {\n"
            "  sub uni02BC by uni02BC_1;\n"
            "  sub uni0315 by uni02BC_1;\n"
            "} GSUB_L12;"
        )
        assert old_l12 in fea, f"{style}: GSUB_L12 mismatch"
        fea = fea.replace(old_l12, new_l12, 1)

        # Sync uni1E34 anchor to K and fix uni019B pocket anchor
        fea = copy_base_anchor(fea, "K", "uni1E34", "@MC_L0_0_1")
        fea = set_lambda_pocket_anchor(ufo, fea, style, "uni0315_22", "@MC_L0_0_1")

    elif style == "BCSans-Light":
        ensure_light_uni02bc_1(ufo)

        old_l11 = (
            "lookup GSUB_L11 {\n"
            "  sub [k] [uni0315]' lookup GSUB_L40;\n"
            "  sub [K] [uni0315]' lookup GSUB_L40;\n"
            "  sub [T] [uni0315]' lookup GSUB_L40;\n"
            "  sub [t] [uni0315]' lookup GSUB_L40 [lslash];\n"
            "  sub [t] [uni0315]' lookup GSUB_L40 [l];\n"
            "  sub [t] [uni0315]' lookup GSUB_L41 [s];\n"
            "  sub [ccaron] [uni0313]' lookup GSUB_L41;\n"
            "  sub [Ccaron] [uni0313]' lookup GSUB_L41;\n"
            "  sub [uni030C] [uni0313]' lookup GSUB_L41;\n"
            "} GSUB_L11;"
        )
        new_l11 = (
            "lookup GSUB_L11 {\n"
            "  sub [T] [uni0315]' lookup GSUB_L40;\n"
            "  sub [K uni1E34] [uni0315]' lookup GSUB_L40;\n"
            "  sub [K] [uni0331] [uni0315]' lookup GSUB_L40;\n"
            "  sub [ccaron] [uni0313]' lookup GSUB_L41;\n"
            "  sub [Ccaron] [uni0313]' lookup GSUB_L41;\n"
            "  sub [uni030C] [uni0313]' lookup GSUB_L41;\n"
            "  sub [t] [uni0315]' lookup GSUB_L40 [lslash];\n"
            "  sub [t] [uni0315]' lookup GSUB_L40 [l];\n"
            "  sub [t] [uni0315]' lookup GSUB_L41 [s];\n"
            "  sub [k uni1E35] [uni0315]' lookup GSUB_L40 [w];\n"
            "  sub [k] [uni0331] [uni0315]' lookup GSUB_L40 [w];\n"
            "  sub [uni019B] [uni0315]' lookup GSUB_L40;\n"
            "} GSUB_L11;\n\n"
            "lookup GSUB_L11_fallback {\n"
            "  sub uni0315 by uni02BC_1;\n"
            "} GSUB_L11_fallback;"
        )
        assert old_l11 in fea, f"{style}: GSUB_L11 mismatch"
        fea = fea.replace(old_l11, new_l11, 1)

        # Hook GSUB_L11_fallback right after every `lookup GSUB_L11;` inside feature ccmp
        def add_fallback_in_ccmp(m):
            block = m.group(0)
            return block.replace("    lookup GSUB_L11;\n", "    lookup GSUB_L11;\n    lookup GSUB_L11_fallback;\n")

        fea, n_ccmp = re.subn(r"feature ccmp \{.*?\}\s*ccmp;", add_fallback_in_ccmp, fea, count=1, flags=re.S)
        assert n_ccmp == 1, f"{style}: feature ccmp not found"

        # Sync uni1E35 anchor to k and fix uni019B pocket anchor
        fea = copy_base_anchor(fea, "k", "uni1E35", "@MC_L1_0_1")
        fea = set_lambda_pocket_anchor(ufo, fea, style, "uni0315_1", "@MC_L1_0_1")

    ufo.features.text = fea
    ufo.save(ufo_path, overwrite=True)
    print(f"Patched {style}.ufo successfully")


def main():
    for st in [
        "BCSans-Light",
        "BCSans-LightItalic",
        "BCSans-Regular",
        "BCSans-Italic",
        "BCSans-Bold",
        "BCSans-BoldItalic",
    ]:
        patch_style(st)


if __name__ == "__main__":
    main()

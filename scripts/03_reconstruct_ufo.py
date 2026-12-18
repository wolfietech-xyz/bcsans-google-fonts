"""Phase 3 & 4: Reconstruct editable UFO 3 sources with preserved quadratic outlines
and recovered human-readable OpenType features (GSUB, GPOS kern/mark/mkmk, GDEF).
"""
import argparse
from collections import defaultdict
from pathlib import Path
import extractor
import ufoLib2
from fontTools.ttLib import TTFont

REPO = Path(__file__).resolve().parent.parent
REF_PRINT = REPO / "reference" / "print"
SOURCES = REPO / "sources"
SOURCES.mkdir(exist_ok=True)

STYLE_MAP = {
    "BCSans-Light": "2023_03_14_BCSans-Light_2g.ttf",
    "BCSans-LightItalic": "2023_01_01_BCSans-LightItalic_2f.ttf",
    "BCSans-Regular": "2023_01_01_BCSans-Regular_2f.ttf",
    "BCSans-Italic": "2023_01_01_BCSans-Italic_2f.ttf",
    "BCSans-Bold": "2023_01_01_BCSans-Bold_2f.ttf",
    "BCSans-BoldItalic": "2023_01_01_BCSans-BoldItalic_2f.ttf",
}


def fmt_anchor(a) -> str:
    if a is None:
        return "<anchor NULL>"
    return f"<anchor {a.XCoordinate} {a.YCoordinate}>"


def fmt_value_record(vr) -> str:
    if vr is None:
        return "0"
    xadv = getattr(vr, "XAdvance", 0) or 0
    xpos = getattr(vr, "XPlacement", 0) or 0
    ypos = getattr(vr, "YPlacement", 0) or 0
    yadv = getattr(vr, "YAdvance", 0) or 0
    if xpos == 0 and ypos == 0 and yadv == 0:
        return str(xadv)
    return f"<{xpos} {ypos} {xadv} {yadv}>"


def unwrap_subtable(st):
    return st.ExtSubTable if hasattr(st, "ExtSubTable") else st


def lookup_flags_str(flag: int, mark_filter_set=None) -> str:
    parts = []
    if flag & 0x0001:
        parts.append("RightToLeft")
    if flag & 0x0002:
        parts.append("IgnoreBaseGlyphs")
    if flag & 0x0004:
        parts.append("IgnoreLigatures")
    if flag & 0x0008:
        parts.append("IgnoreMarks")
    mtype = (flag & 0xFF00) >> 8
    if mtype:
        parts.append(f"MarkAttachmentType @GDEF_MARK_CLASS_{mtype}")
    return " ".join(parts)


def recover_gdef_fea(font: TTFont) -> tuple[list[str], list[str]]:
    """Recover GDEF GlyphClassDef + MarkAttachClassDef as FEA lines."""
    class_defs_lines = []
    gdef_lines = []
    if "GDEF" not in font:
        return class_defs_lines, gdef_lines
    gd = font["GDEF"].table

    if gd.MarkAttachClassDef and gd.MarkAttachClassDef.classDefs:
        by_cls = defaultdict(list)
        for gname, c in gd.MarkAttachClassDef.classDefs.items():
            by_cls[c].append(gname)
        for c in sorted(by_cls):
            class_defs_lines.append(f"@GDEF_MARK_CLASS_{c} = [{' '.join(sorted(by_cls[c]))}];")

    if gd.GlyphClassDef and gd.GlyphClassDef.classDefs:
        bases, ligs, marks, comps = [], [], [], []
        for gname, c in gd.GlyphClassDef.classDefs.items():
            if c == 1:
                bases.append(gname)
            elif c == 2:
                ligs.append(gname)
            elif c == 3:
                marks.append(gname)
            elif c == 4:
                comps.append(gname)
        gdef_lines.append("table GDEF {")
        gdef_lines.append(
            f"  GlyphClassDef [{' '.join(sorted(bases))}], "
            f"[{' '.join(sorted(ligs))}], "
            f"[{' '.join(sorted(marks))}], "
            f"[{' '.join(sorted(comps))}];"
        )
        gdef_lines.append("} GDEF;")
    return class_defs_lines, gdef_lines


def collect_langsys(font: TTFont) -> list[tuple[str, str]]:
    seen = []
    for tag in ("GSUB", "GPOS"):
        if tag not in font or not font[tag].table.ScriptList:
            continue
        for sr in font[tag].table.ScriptList.ScriptRecord:
            sc = sr.ScriptTag
            if (sc, "dflt") not in seen:
                seen.append((sc, "dflt"))
            for lr in sr.Script.LangSysRecord or []:
                pair = (sc, lr.LangSysTag)
                if pair not in seen:
                    seen.append(pair)
    return seen


def serialize_gsub(font: TTFont) -> list[str]:
    if "GSUB" not in font:
        return []
    gsub = font["GSUB"].table
    if not gsub.LookupList or not gsub.FeatureList:
        return []

    lines = ["# --- Recovered GSUB Lookups ---"]
    valid_lookups = set()

    # Identify lookups referenced directly by any GSUB feature vs. helper-only lookups
    # invoked solely via contextual SubstLookupRecord. Emit helper-only lookups first so
    # contextual lookups can reference them without forward-reference errors, while
    # preserving the EXACT original LookupList execution order of every feature lookup!
    feature_referenced = {
        li
        for fr in gsub.FeatureList.FeatureRecord
        for li in fr.Feature.LookupListIndex
    }
    ordered_indices = [
        i for i in range(len(gsub.LookupList.Lookup)) if i not in feature_referenced
    ] + [
        i for i in range(len(gsub.LookupList.Lookup)) if i in feature_referenced
    ]

    for idx in ordered_indices:
        lookup = gsub.LookupList.Lookup[idx]
        lk_name = f"GSUB_L{idx}"
        body = []
        lf = lookup_flags_str(lookup.LookupFlag)
        if lf:
            body.append(f"  lookupflag {lf};")

        for raw_st in lookup.SubTable:
            st = unwrap_subtable(raw_st)
            ltype = st.LookupType
            if ltype == 1:  # SingleSubst
                for src, dst in sorted(st.mapping.items()):
                    body.append(f"  sub {src} by {dst};")
            elif ltype == 2:  # MultipleSubst
                for src, dsts in sorted(st.mapping.items()):
                    body.append(f"  sub {src} by {' '.join(dsts)};")
            elif ltype == 3:  # AlternateSubst
                for src, alts in sorted(st.alternates.items()):
                    body.append(f"  sub {src} from [{' '.join(alts)}];")
            elif ltype == 4:  # LigatureSubst
                for first, ligs in sorted(st.ligatures.items()):
                    for lig in ligs:
                        seq = [first] + list(lig.Component)
                        body.append(f"  sub {' '.join(seq)} by {lig.LigGlyph};")
            elif ltype == 6 and st.Format == 3:  # ChainContextSubst Format 3
                back = " ".join(f"[{' '.join(c.glyphs)}]" for c in reversed(st.BacktrackCoverage))
                ahead = " ".join(f"[{' '.join(c.glyphs)}]" for c in st.LookAheadCoverage)
                by_pos = defaultdict(list)
                for r in sorted(st.SubstLookupRecord, key=lambda r: r.SequenceIndex):
                    if r.LookupListIndex in valid_lookups:
                        by_pos[r.SequenceIndex].append(f"lookup GSUB_L{r.LookupListIndex}")
                if not by_pos:
                    continue
                inp_parts = []
                for pi, cov in enumerate(st.InputCoverage):
                    part = f"[{' '.join(cov.glyphs)}]'"
                    if pi in by_pos:
                        part += " " + " ".join(by_pos[pi])
                    inp_parts.append(part)
                ctx = " ".join(x for x in (back, " ".join(inp_parts), ahead) if x)
                body.append(f"  sub {ctx};")
            elif ltype == 5 and st.Format == 3:  # ContextSubst Format 3
                by_pos = defaultdict(list)
                for r in sorted(st.SubstLookupRecord, key=lambda r: r.SequenceIndex):
                    if r.LookupListIndex in valid_lookups:
                        by_pos[r.SequenceIndex].append(f"lookup GSUB_L{r.LookupListIndex}")
                if not by_pos:
                    continue
                parts = []
                for pi, cov in enumerate(st.Coverage):
                    p = f"[{' '.join(cov.glyphs)}]'"
                    if pi in by_pos:
                        p += " " + " ".join(by_pos[pi])
                    parts.append(p)
                body.append(f"  sub {' '.join(parts)};")

        if any(not b.strip().startswith("lookupflag") for b in body):
            valid_lookups.add(idx)
            lines.append(f"lookup {lk_name} {{")
            lines.extend(body)
            lines.append(f"}} {lk_name};")

    # Map features -> script -> langsys -> lookup indices
    feat_map = defaultdict(lambda: defaultdict(list))
    if gsub.ScriptList:
        for sr in gsub.ScriptList.ScriptRecord:
            sc = sr.ScriptTag
            lang_entries = [("dflt", sr.Script.DefaultLangSys)] if sr.Script.DefaultLangSys else []
            for lr in sr.Script.LangSysRecord or []:
                lang_entries.append((lr.LangSysTag, lr.LangSys))
            for ltag, lsys in lang_entries:
                for fidx in lsys.FeatureIndex:
                    fr = gsub.FeatureList.FeatureRecord[fidx]
                    lks = [li for li in fr.Feature.LookupListIndex if li in valid_lookups]
                    if lks:
                        feat_map[fr.FeatureTag][(sc, ltag)] = lks

    lines.append("\n# --- Recovered GSUB Features ---")
    for ftag in sorted(feat_map):
        lines.append(f"feature {ftag} {{")
        if ftag == "aalt":
            seen_lks = []
            for lks in feat_map[ftag].values():
                for li in lks:
                    if li not in seen_lks:
                        seen_lks.append(li)
            for li in seen_lks:
                lines.append(f"  lookup GSUB_L{li};")
            lines.append(f"}} {ftag};")
            continue
        by_sc = defaultdict(list)
        for (sc, ltag), lks in feat_map[ftag].items():
            by_sc[sc].append((ltag, lks))
        for sc in sorted(by_sc):
            lines.append(f"  script {sc};")
            for ltag, lks in sorted(by_sc[sc], key=lambda x: (x[0] != "dflt", x[0])):
                if ltag != "dflt":
                    lines.append(f"  language {ltag};")
                for li in lks:
                    lines.append(f"    lookup GSUB_L{li};")
        lines.append(f"}} {ftag};")

    return lines


def serialize_gpos(font: TTFont) -> list[str]:
    if "GPOS" not in font:
        return []
    gpos = font["GPOS"].table
    if not gpos.LookupList or not gpos.FeatureList:
        return []

    lines = ["\n# --- Recovered GPOS Lookups ---"]
    valid_lookups = set()

    for idx, lookup in enumerate(gpos.LookupList.Lookup):
        lk_name = f"GPOS_L{idx}"
        body = []
        lf = lookup_flags_str(lookup.LookupFlag)
        if lf:
            body.append(f"  lookupflag {lf};")

        mc_counter = 0
        for raw_st in lookup.SubTable:
            st = unwrap_subtable(raw_st)
            ltype = st.LookupType
            if ltype == 2:  # PairPos (kerning)
                if st.Format == 1:
                    for g1, pset in zip(st.Coverage.glyphs, st.PairSet):
                        for pvr in pset.PairValueRecord:
                            v1 = fmt_value_record(pvr.Value1)
                            if v1 != "0":
                                body.append(f"  pos {g1} {pvr.SecondGlyph} {v1};")
                elif st.Format == 2:
                    c1_map = defaultdict(list)
                    c2_map = defaultdict(list)
                    cov_set = set(st.Coverage.glyphs)
                    for g in cov_set:
                        c1_map[st.ClassDef1.classDefs.get(g, 0)].append(g)
                    for g, c in st.ClassDef2.classDefs.items():
                        c2_map[c].append(g)
                    for c1_idx, cls1_rec in enumerate(st.Class1Record):
                        g1s = sorted(c1_map.get(c1_idx, []))
                        if not g1s:
                            continue
                        for c2_idx, cls2_rec in enumerate(cls1_rec.Class2Record):
                            if c2_idx == 0:
                                continue
                            g2s = sorted(c2_map.get(c2_idx, []))
                            if not g2s:
                                continue
                            v1 = fmt_value_record(cls2_rec.Value1)
                            if v1 != "0":
                                body.append(f"  pos [{' '.join(g1s)}] [{' '.join(g2s)}] {v1};")
            elif ltype == 4:  # MarkBasePos
                # Emit markClass definitions scoped to this lookup
                mc_prefix = f"@MC_L{idx}_{mc_counter}"
                mc_counter += 1
                for mg, mrec in zip(st.MarkCoverage.glyphs, st.MarkArray.MarkRecord):
                    body.append(f"  markClass {mg} {fmt_anchor(mrec.MarkAnchor)} {mc_prefix}_{mrec.Class};")
                used_classes = {mrec.Class for mrec in st.MarkArray.MarkRecord}
                for bg, brec in zip(st.BaseCoverage.glyphs, st.BaseArray.BaseRecord):
                    parts = []
                    for ci, anc in enumerate(brec.BaseAnchor):
                        if anc is not None and ci in used_classes:
                            parts.append(f"{fmt_anchor(anc)} mark {mc_prefix}_{ci}")
                    if parts:
                        body.append(f"  pos base {bg} " + " ".join(parts) + ";")
            elif ltype == 6:  # MarkMarkPos
                mc_prefix = f"@MM_L{idx}_{mc_counter}"
                mc_counter += 1
                for mg, mrec in zip(st.Mark1Coverage.glyphs, st.Mark1Array.MarkRecord):
                    body.append(f"  markClass {mg} {fmt_anchor(mrec.MarkAnchor)} {mc_prefix}_{mrec.Class};")
                used_classes = {mrec.Class for mrec in st.Mark1Array.MarkRecord}
                for m2g, m2rec in zip(st.Mark2Coverage.glyphs, st.Mark2Array.Mark2Record):
                    parts = []
                    for ci, anc in enumerate(m2rec.Mark2Anchor):
                        if anc is not None and ci in used_classes:
                            parts.append(f"{fmt_anchor(anc)} mark {mc_prefix}_{ci}")
                    if parts:
                        body.append(f"  pos mark {m2g} " + " ".join(parts) + ";")

        if any(not b.strip().startswith("lookupflag") for b in body):
            valid_lookups.add(idx)
            # MarkClass declarations must sit outside lookup block in AFDKO FEA
            mark_decls = [b.strip() for b in body if b.strip().startswith("markClass ")]
            inner = [b for b in body if not b.strip().startswith("markClass ")]
            lines.extend(mark_decls)
            lines.append(f"lookup {lk_name} {{")
            lines.extend(inner)
            lines.append(f"}} {lk_name};")

    feat_map = defaultdict(lambda: defaultdict(list))
    if gpos.ScriptList:
        for sr in gpos.ScriptList.ScriptRecord:
            sc = sr.ScriptTag
            lang_entries = [("dflt", sr.Script.DefaultLangSys)] if sr.Script.DefaultLangSys else []
            for lr in sr.Script.LangSysRecord or []:
                lang_entries.append((lr.LangSysTag, lr.LangSys))
            for ltag, lsys in lang_entries:
                for fidx in lsys.FeatureIndex:
                    fr = gpos.FeatureList.FeatureRecord[fidx]
                    lks = [li for li in fr.Feature.LookupListIndex if li in valid_lookups]
                    if lks:
                        feat_map[fr.FeatureTag][(sc, ltag)] = lks

    lines.append("\n# --- Recovered GPOS Features ---")
    for ftag in sorted(feat_map):
        lines.append(f"feature {ftag} {{")
        by_sc = defaultdict(list)
        for (sc, ltag), lks in feat_map[ftag].items():
            by_sc[sc].append((ltag, lks))
        for sc in sorted(by_sc):
            lines.append(f"  script {sc};")
            for ltag, lks in sorted(by_sc[sc], key=lambda x: (x[0] != "dflt", x[0])):
                if ltag != "dflt":
                    lines.append(f"  language {ltag};")
                for li in lks:
                    lines.append(f"    lookup GPOS_L{li};")
        lines.append(f"}} {ftag};")

    return lines


def build_fea(font: TTFont) -> str:
    header = ["# Reconstructed OpenType features for BC Sans 2.0"]
    for sc, ltag in collect_langsys(font):
        header.append(f"languagesystem {sc} {ltag};")
    header.append("")

    gdef_classes, gdef_table = recover_gdef_fea(font)
    gsub_lines = serialize_gsub(font)
    gpos_lines = serialize_gpos(font)

    return "\n".join(header + gdef_classes + [""] + gsub_lines + gpos_lines + [""] + gdef_table) + "\n"


def reconstruct_style(style: str):
    ttf_path = REF_PRINT / STYLE_MAP[style]
    ufo_path = SOURCES / f"{style}.ufo"
    print(f"Reconstructing {style} from {ttf_path.name} -> {ufo_path.name} ...")

    ufo = ufoLib2.Font()
    extractor.extractUFO(str(ttf_path), ufo, doKerning=False, doFeatures=False)

    # Clear extractor's partial kerning so our exact recovered GPOS kern/mark/mkmk in features.fea
    # is the single authoritative source (avoiding duplicate kern lookups).
    ufo.kerning.clear()
    ufo.groups.clear()

    ft = TTFont(ttf_path)
    # Preserve exact glyph order & critical OS/2 / hhea / head / name metadata
    ufo.glyphOrder = ft.getGlyphOrder()
    os2 = ft["OS/2"]
    hhea = ft["hhea"]
    head = ft["head"]
    post = ft["post"]

    info = ufo.info
    info.unitsPerEm = head.unitsPerEm
    info.ascender = os2.sTypoAscender
    info.descender = os2.sTypoDescender
    info.xHeight = getattr(os2, "sxHeight", None)
    info.capHeight = getattr(os2, "sCapHeight", None)
    info.italicAngle = post.italicAngle
    info.openTypeHeadLowestRecPPEM = head.lowestRecPPEM
    info.openTypeHheaAscender = hhea.ascent
    info.openTypeHheaDescender = hhea.descent
    info.openTypeHheaLineGap = hhea.lineGap
    info.openTypeOS2TypoAscender = os2.sTypoAscender
    info.openTypeOS2TypoDescender = os2.sTypoDescender
    info.openTypeOS2TypoLineGap = os2.sTypoLineGap
    info.openTypeOS2WinAscent = os2.usWinAscent
    info.openTypeOS2WinDescent = os2.usWinDescent
    info.openTypeOS2WeightClass = os2.usWeightClass
    info.openTypeOS2WidthClass = os2.usWidthClass
    info.openTypeOS2VendorID = os2.achVendID
    # UFO 3 openTypeOS2Selection only permits bits 1,2,3,4,7,8,9 (0,5,6 come from styleMapStyleName)
    info.openTypeOS2Selection = [bit for bit in (1, 2, 3, 4, 7, 8, 9) if os2.fsSelection & (1 << bit)]
    info.postscriptUnderlinePosition = post.underlinePosition
    info.postscriptUnderlineThickness = post.underlineThickness

    # Recover full GSUB + GPOS + GDEF into features.fea
    fea_text = build_fea(ft)
    ufo.features.text = fea_text

    ufo.save(ufo_path, overwrite=True)
    print(f"  Saved {ufo_path} ({len(ufo)} glyphs, features.fea={len(fea_text.splitlines())} lines)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("styles", nargs="*", default=list(STYLE_MAP.keys()))
    args = ap.parse_args()
    for style in args.styles:
        reconstruct_style(style)


if __name__ == "__main__":
    main()

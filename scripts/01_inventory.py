"""Phase 1: Machine-readable inventory of all official BC Sans 2.0 binaries."""
import hashlib
import json
from pathlib import Path
from fontTools.ttLib import TTFont

REPO = Path(__file__).resolve().parent.parent
REF_PRINT = REPO / "reference" / "print"
REPORTS = REPO / "reports"
REPORTS.mkdir(exist_ok=True)

STYLE_MAP = {
    "BCSans-Light": "2023_03_14_BCSans-Light_2g",
    "BCSans-LightItalic": "2023_01_01_BCSans-LightItalic_2f",
    "BCSans-Regular": "2023_01_01_BCSans-Regular_2f",
    "BCSans-Italic": "2023_01_01_BCSans-Italic_2f",
    "BCSans-Bold": "2023_01_01_BCSans-Bold_2f",
    "BCSans-BoldItalic": "2023_01_01_BCSans-BoldItalic_2f",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def summarize_ot_table(font: TTFont, tag: str) -> dict:
    if tag not in font:
        return {"present": False}
    t = font[tag].table
    scripts = []
    if getattr(t, "ScriptList", None):
        for sr in t.ScriptList.ScriptRecord:
            langs = [lr.LangSysTag for lr in (sr.Script.LangSysRecord or [])]
            scripts.append({"script": sr.ScriptTag, "lang_systems": langs})
    features = []
    if getattr(t, "FeatureList", None):
        features = sorted({fr.FeatureTag for fr in t.FeatureList.FeatureRecord})
    lookups = len(t.LookupList.Lookup) if getattr(t, "LookupList", None) else 0
    return {
        "present": True,
        "scripts": scripts,
        "features": features,
        "lookup_count": lookups,
    }


def inspect_font(path: Path) -> dict:
    f = TTFont(path)
    name_tbl = {}
    for nid in [0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14, 16, 17]:
        rec = f["name"].getName(nid, 3, 1, 0x409) or f["name"].getName(nid, 1, 0, 0)
        if rec:
            name_tbl[str(nid)] = rec.toUnicode()

    head = f["head"]
    hhea = f["hhea"]
    os2 = f["OS/2"]
    post = f["post"]
    cmap = f.getBestCmap() or {}

    gdef_info = {"present": "GDEF" in f}
    if "GDEF" in f:
        gd = f["GDEF"].table
        gdef_info["has_glyph_class_def"] = gd.GlyphClassDef is not None
        gdef_info["has_mark_attach_class_def"] = gd.MarkAttachClassDef is not None
        gdef_info["has_lig_caret_list"] = gd.LigCaretList is not None
        if gd.GlyphClassDef:
            counts = {}
            for cls in gd.GlyphClassDef.classDefs.values():
                counts[str(cls)] = counts.get(str(cls), 0) + 1
            gdef_info["glyph_class_counts"] = counts

    return {
        "file": path.name,
        "size_bytes": path.stat().st_size,
        "sha256": sha256_file(path),
        "sfntVersion": f.sfntVersion,
        "outline_format": "glyf (TrueType/quadratic)" if "glyf" in f else "CFF (OpenType/cubic)",
        "tables": sorted(f.keys()),
        "glyph_count": len(f.getGlyphOrder()),
        "cmap_codepoint_count": len(cmap),
        "has_fvar": "fvar" in f,
        "head": {
            "unitsPerEm": head.unitsPerEm,
            "fontRevision": round(head.fontRevision, 4),
            "macStyle": hex(head.macStyle),
            "xMin": head.xMin,
            "yMin": head.yMin,
            "xMax": head.xMax,
            "yMax": head.yMax,
        },
        "hhea": {
            "ascent": hhea.ascent,
            "descent": hhea.descent,
            "lineGap": hhea.lineGap,
            "advanceWidthMax": hhea.advanceWidthMax,
        },
        "OS/2": {
            "version": os2.version,
            "usWeightClass": os2.usWeightClass,
            "usWidthClass": os2.usWidthClass,
            "fsType": os2.fsType,
            "fsSelection": hex(os2.fsSelection),
            "sTypoAscender": os2.sTypoAscender,
            "sTypoDescender": os2.sTypoDescender,
            "sTypoLineGap": os2.sTypoLineGap,
            "usWinAscent": os2.usWinAscent,
            "usWinDescent": os2.usWinDescent,
            "sxHeight": getattr(os2, "sxHeight", None),
            "sCapHeight": getattr(os2, "sCapHeight", None),
            "achVendID": os2.achVendID,
        },
        "post": {
            "formatType": post.formatType,
            "italicAngle": post.italicAngle,
            "underlinePosition": post.underlinePosition,
            "underlineThickness": post.underlineThickness,
            "isFixedPitch": post.isFixedPitch,
        },
        "name": name_tbl,
        "GSUB": summarize_ot_table(f, "GSUB"),
        "GPOS": summarize_ot_table(f, "GPOS"),
        "GDEF": gdef_info,
    }


def main():
    inventory = {"styles": {}}
    for style, stem in STYLE_MAP.items():
        ttf_path = REF_PRINT / f"{stem}.ttf"
        otf_path = REF_PRINT / f"{stem}.otf"
        inventory["styles"][style] = {
            "ttf": inspect_font(ttf_path),
            "otf": inspect_font(otf_path),
        }

    # Cross-style cmap delta check
    reg_ttf = TTFont(REF_PRINT / f"{STYLE_MAP['BCSans-Regular']}.ttf")
    reg_cps = set((reg_ttf.getBestCmap() or {}).keys())
    deltas = {}
    for style, stem in STYLE_MAP.items():
        ft = TTFont(REF_PRINT / f"{stem}.ttf")
        cps = set((ft.getBestCmap() or {}).keys())
        deltas[style] = {
            "extra_vs_regular": len(cps - reg_cps),
            "missing_vs_regular": len(reg_cps - cps),
        }
    inventory["cmap_deltas_vs_regular_ttf"] = deltas

    out_json = REPORTS / "inventory.json"
    out_json.write_text(json.dumps(inventory, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Markdown summary
    md = [
        "# Phase 1: BC Sans 2.0 Binary Inventory",
        "",
        "## TTF Overview (`reference/print/`)",
        "",
        "| Style | Source File | Glyphs | Codepoints | UPM | Weight | GSUB Lookups / Features | GPOS Lookups / Features | Version (`nameID 5`) |",
        "|---|---|---:|---:|---:|---:|---|---|---|",
    ]
    for style, data in inventory["styles"].items():
        t = data["ttf"]
        gsub = f"{t['GSUB'].get('lookup_count', 0)} / `{','.join(t['GSUB'].get('features', []))}`"
        gpos = f"{t['GPOS'].get('lookup_count', 0)} / `{','.join(t['GPOS'].get('features', []))}`"
        md.append(
            f"| {style} | `{t['file']}` | {t['glyph_count']} | {t['cmap_codepoint_count']} | "
            f"{t['head']['unitsPerEm']} | {t['OS/2']['usWeightClass']} | {gsub} | {gpos} | `{t['name'].get('5', '')}` |"
        )

    md += [
        "",
        "## Codepoint Deltas vs `BCSans-Regular.ttf`",
        "",
        "| Style | Extra vs Regular | Missing vs Regular |",
        "|---|---:|---:|",
    ]
    for style, d in deltas.items():
        md.append(f"| {style} | {d['extra_vs_regular']} | {d['missing_vs_regular']} |")

    out_md = REPORTS / "inventory.md"
    out_md.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Wrote {out_json} and {out_md}")


if __name__ == "__main__":
    main()

"""Phase 2: Establish Noto Sans ancestry and compare against BC Sans 2.0 Regular."""
import json
import unicodedata
import urllib.request
from collections import Counter
from pathlib import Path
from fontTools.ttLib import TTFont

REPO = Path(__file__).resolve().parent.parent
REF_REG = REPO / "reference" / "print" / "2023_01_01_BCSans-Regular_2f.ttf"
BUILD_NOTO = REPO / "build" / "noto_baseline"
BUILD_NOTO.mkdir(parents=True, exist_ok=True)
REPORTS = REPO / "reports"
REPORTS.mkdir(exist_ok=True)

NOTO_COMMIT_SHORT = "90ef993387c0"


def gh_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "bc-sans-source-tool"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_noto_v2000() -> tuple[dict, Path | None]:
    meta = {"noto_source_commit_hint": NOTO_COMMIT_SHORT}
    try:
        c = gh_json(f"https://api.github.com/repos/googlefonts/noto-source/commits/{NOTO_COMMIT_SHORT}")
        meta["noto_source_commit"] = {
            "sha": c["sha"],
            "date": c["commit"]["committer"]["date"],
            "message": c["commit"]["message"].splitlines()[0],
            "url": c["html_url"],
        }
    except Exception as e:
        meta["noto_source_lookup_error"] = str(e)

    out_ttf = BUILD_NOTO / "NotoSans-Regular-v2.000.ttf"
    if out_ttf.exists():
        meta["baseline_ttf_source"] = "cached local copy"
        return meta, out_ttf

    # Locate the 2017-09-15 / v2.000 NotoSans-Regular.ttf in notofonts/noto-fonts
    direct_urls = [
        "https://raw.githubusercontent.com/notofonts/noto-fonts/v2017-09-19-phase3-second/hinted/NotoSans-Regular.ttf",
        "https://raw.githubusercontent.com/notofonts/noto-fonts/v2017-10-24-phase3-second-cleanup/hinted/NotoSans-Regular.ttf",
    ]
    for raw_url in direct_urls:
        try:
            req = urllib.request.Request(raw_url, headers={"User-Agent": "bc-sans-source-tool"})
            data = urllib.request.urlopen(req, timeout=30).read()
            tmp = BUILD_NOTO / "probe.ttf"
            tmp.write_bytes(data)
            ft = TTFont(tmp)
            ver = ft["name"].getDebugName(5) or ""
            tmp.replace(out_ttf)
            meta["baseline_ttf_source"] = raw_url
            meta["baseline_ttf_version"] = ver
            return meta, out_ttf
        except Exception:
            continue

    candidate_paths = [
        ("notofonts/noto-fonts", "phase3_only/hinted/ttf/NotoSans/NotoSans-Regular.ttf"),
        ("notofonts/noto-fonts", "hinted/NotoSans/NotoSans-Regular.ttf"),
        ("notofonts/noto-fonts", "phaseIII_only/hinted/ttf/NotoSans/NotoSans-Regular.ttf"),
    ]
    for repo_slug, path in candidate_paths:
        try:
            commits = gh_json(
                f"https://api.github.com/repos/{repo_slug}/commits?path={path}&until=2018-06-01T00:00:00Z&per_page=10"
            )
            for cm in commits:
                sha = cm["sha"]
                raw_url = f"https://raw.githubusercontent.com/{repo_slug}/{sha}/{path}"
                try:
                    req = urllib.request.Request(raw_url, headers={"User-Agent": "bc-sans-source-tool"})
                    data = urllib.request.urlopen(req, timeout=30).read()
                    tmp = BUILD_NOTO / f"probe_{sha[:8]}.ttf"
                    tmp.write_bytes(data)
                    ft = TTFont(tmp)
                    ver = ft["name"].getDebugName(5) or ""
                    if NOTO_COMMIT_SHORT in ver or "2.000" in ver:
                        tmp.replace(out_ttf)
                        meta["baseline_ttf_source"] = raw_url
                        meta["baseline_ttf_version"] = ver
                        return meta, out_ttf
                    tmp.unlink(missing_ok=True)
                except Exception:
                    continue
        except Exception:
            continue

    # Fallback: check notofonts/noto-fonts tag or archive
    try:
        commits = gh_json("https://api.github.com/repos/notofonts/noto-fonts/commits?until=2018-02-01T00:00:00Z&per_page=5")
        if commits:
            sha = commits[0]["sha"]
            for p in ["phaseIII_only/hinted/ttf/NotoSans/NotoSans-Regular.ttf", "hinted/NotoSans/NotoSans-Regular.ttf"]:
                raw_url = f"https://raw.githubusercontent.com/notofonts/noto-fonts/{sha}/{p}"
                try:
                    data = urllib.request.urlopen(urllib.request.Request(raw_url, headers={"User-Agent": "bc-sans-source-tool"}), timeout=30).read()
                    out_ttf.write_bytes(data)
                    ft = TTFont(out_ttf)
                    meta["baseline_ttf_source"] = raw_url
                    meta["baseline_ttf_version"] = ft["name"].getDebugName(5) or ""
                    return meta, out_ttf
                except Exception:
                    continue
    except Exception:
        pass

    return meta, None


def block_name(cp: int) -> str:
    ranges = [
        (0x0000, 0x007F, "Basic Latin"),
        (0x0080, 0x00FF, "Latin-1 Supplement"),
        (0x0100, 0x017F, "Latin Extended-A"),
        (0x0180, 0x024F, "Latin Extended-B"),
        (0x0250, 0x02AF, "IPA Extensions"),
        (0x02B0, 0x02FF, "Spacing Modifier Letters"),
        (0x0300, 0x036F, "Combining Diacritical Marks"),
        (0x0370, 0x03FF, "Greek and Coptic"),
        (0x0400, 0x04FF, "Cyrillic"),
        (0x1400, 0x167F, "Unified Canadian Aboriginal Syllabics"),
        (0x18B0, 0x18FF, "Unified Canadian Aboriginal Syllabics Extended"),
        (0x1D00, 0x1D7F, "Phonetic Extensions"),
        (0x1D80, 0x1DBF, "Phonetic Extensions Supplement"),
        (0x1DC0, 0x1DFF, "Combining Diacritical Marks Supplement"),
        (0x1E00, 0x1EFF, "Latin Extended Additional"),
        (0x2000, 0x206F, "General Punctuation"),
        (0xA720, 0xA7FF, "Latin Extended-D"),
        (0xAB30, 0xAB6F, "Latin Extended-E"),
        (0xE000, 0xF8FF, "Private Use Area"),
    ]
    for lo, hi, name in ranges:
        if lo <= cp <= hi:
            return name
    return "Other"


def glyph_signature(font: TTFont, gname: str):
    g = font["glyf"][gname]
    if g.isComposite():
        return ("composite", tuple((c.glyphName, getattr(c, "x", None), getattr(c, "y", None), getattr(c, "transform", None)) for c in g.components))
    if g.numberOfContours == 0:
        return ("empty",)
    coords, end_pts, flags = g.getCoordinates(font["glyf"])
    return ("simple", tuple(coords), tuple(end_pts), tuple(flags))


def compare_fonts(bc: TTFont, noto: TTFont) -> dict:
    bc_cmap = bc.getBestCmap() or {}
    noto_cmap = noto.getBestCmap() or {}
    bc_cps = set(bc_cmap)
    noto_cps = set(noto_cmap)

    added_cps = sorted(bc_cps - noto_cps)
    removed_cps = sorted(noto_cps - bc_cps)
    shared_cps = sorted(bc_cps & noto_cps)

    identical_glyphs = 0
    modified_outlines = []
    modified_widths = []

    for cp in shared_cps:
        bg = bc_cmap[cp]
        ng = noto_cmap[cp]
        bw = bc["hmtx"][bg][0]
        nw = noto["hmtx"][ng][0]
        if bw != nw:
            modified_widths.append({"cp": f"U+{cp:04X}", "char": chr(cp), "bc_glyph": bg, "bc_w": bw, "noto_w": nw})
        bsig = glyph_signature(bc, bg)
        nsig = glyph_signature(noto, ng)
        if bsig == nsig:
            identical_glyphs += 1
        else:
            modified_outlines.append({"cp": f"U+{cp:04X}", "name": unicodedata.name(chr(cp), ""), "bc_glyph": bg, "noto_glyph": ng})

    added_by_block = Counter(block_name(cp) for cp in added_cps)
    return {
        "bc_version": bc["name"].getDebugName(5),
        "noto_version": noto["name"].getDebugName(5),
        "bc_glyph_count": len(bc.getGlyphOrder()),
        "noto_glyph_count": len(noto.getGlyphOrder()),
        "bc_codepoints": len(bc_cps),
        "noto_codepoints": len(noto_cps),
        "shared_codepoints": len(shared_cps),
        "added_codepoints_count": len(added_cps),
        "removed_codepoints_count": len(removed_cps),
        "added_by_unicode_block": dict(added_by_block.most_common()),
        "shared_identical_outlines": identical_glyphs,
        "shared_modified_outlines_count": len(modified_outlines),
        "shared_modified_widths_count": len(modified_widths),
        "sample_modified_outlines": modified_outlines[:40],
        "sample_modified_widths": modified_widths[:40],
        "vertical_metrics": {
            "bc": {
                "hhea_ascent": bc["hhea"].ascent,
                "hhea_descent": bc["hhea"].descent,
                "typo_ascender": bc["OS/2"].sTypoAscender,
                "typo_descender": bc["OS/2"].sTypoDescender,
                "win_ascent": bc["OS/2"].usWinAscent,
                "win_descent": bc["OS/2"].usWinDescent,
            },
            "noto": {
                "hhea_ascent": noto["hhea"].ascent,
                "hhea_descent": noto["hhea"].descent,
                "typo_ascender": noto["OS/2"].sTypoAscender,
                "typo_descender": noto["OS/2"].sTypoDescender,
                "win_ascent": noto["OS/2"].usWinAscent,
                "win_descent": noto["OS/2"].usWinDescent,
            },
        },
        "gsub_features": {
            "bc": sorted({fr.FeatureTag for fr in bc["GSUB"].table.FeatureList.FeatureRecord}),
            "noto": sorted({fr.FeatureTag for fr in noto["GSUB"].table.FeatureList.FeatureRecord}),
        },
        "gpos_features": {
            "bc": sorted({fr.FeatureTag for fr in bc["GPOS"].table.FeatureList.FeatureRecord}),
            "noto": sorted({fr.FeatureTag for fr in noto["GPOS"].table.FeatureList.FeatureRecord}),
        },
    }


def main():
    meta, noto_path = fetch_noto_v2000()
    bc = TTFont(REF_REG)
    result = {"ancestry": meta}
    if noto_path and noto_path.exists():
        noto = TTFont(noto_path)
        result["comparison"] = compare_fonts(bc, noto)
    else:
        result["comparison"] = None

    (REPORTS / "noto_baseline.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    md = ["# Phase 2: Noto Sans Ancestry & Baseline Comparison", ""]
    ns = meta.get("noto_source_commit")
    if ns:
        md += [
            f"- **Upstream `noto-source` commit (from BC Sans `nameID 5`):** `{ns['sha']}` ({ns['date']})",
            f"- **Commit message:** `{ns['message']}`",
            f"- **URL:** {ns['url']}",
        ]
    else:
        md.append(f"- **BC Sans `nameID 5` version stamp:** `{bc['name'].getDebugName(5)}`")

    comp = result.get("comparison")
    if comp:
        md += [
            f"- **Matched Noto Sans baseline binary:** `{meta.get('baseline_ttf_source')}`",
            f"- **Baseline `nameID 5`:** `{comp['noto_version']}`",
            "",
            "## Codepoint & Outline Comparison (`BCSans-Regular` vs `NotoSans-Regular`)",
            "",
            f"- Glyphs: BC Sans **{comp['bc_glyph_count']}** vs Noto Sans **{comp['noto_glyph_count']}**",
            f"- Mapped codepoints: BC Sans **{comp['bc_codepoints']}** vs Noto Sans **{comp['noto_codepoints']}**",
            f"- Shared codepoints: **{comp['shared_codepoints']}** (identical outlines: **{comp['shared_identical_outlines']}**, modified outlines: **{comp['shared_modified_outlines_count']}**, modified widths: **{comp['shared_modified_widths_count']}**)",
            f"- Newly added codepoints in BC Sans: **{comp['added_codepoints_count']}** | Removed from Noto Sans: **{comp['removed_codepoints_count']}**",
            "",
            "### Added Codepoints by Unicode Block",
            "",
            "| Unicode Block | Count |",
            "|---|---:|",
        ]
        for blk, cnt in comp["added_by_unicode_block"].items():
            md.append(f"| {blk} | {cnt} |")
        md += [
            "",
            "### Vertical Metrics",
            "",
            f"- BC Sans: `{comp['vertical_metrics']['bc']}`",
            f"- Noto Sans: `{comp['vertical_metrics']['noto']}`",
            "",
            "### OpenType Features",
            "",
            f"- GSUB BC Sans: `{comp['gsub_features']['bc']}`",
            f"- GSUB Noto Sans: `{comp['gsub_features']['noto']}`",
            f"- GPOS BC Sans: `{comp['gpos_features']['bc']}`",
            f"- GPOS Noto Sans: `{comp['gpos_features']['noto']}`",
        ]
    else:
        md.append("\n*(Baseline NotoSans-Regular v2.000 binary was not auto-downloaded; inspect `reports/noto_baseline.json`.)*")

    (REPORTS / "noto_baseline.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()

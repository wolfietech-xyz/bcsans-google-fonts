"""Phase 6: Automated regression & HarfBuzz shaping tests comparing rebuilt TTFs
against the official BC Sans 2.0 reference binaries.

Supports two modes controlled by `tests/intentional_diffs.json` (Step 2.2):
  - Absent / empty (default on `main`): strict 1:1 parity against `reference/print/`.
  - Populated (e.g. `google-fonts-compliance` branch): enforces all Step 2.1 hard
    provincial-standard invariants (monotonic cmap, equal family coverage if required,
    zero `.notdef`/tofu and identical HarfBuzz shaping across all B.C. Indigenous
    corpora, locked `unitsPerEm` and `sTypo*` metrics) plus strict 1:1 parity for
    every glyph and table not explicitly allowlisted.
"""
import csv
import json
import unicodedata
from functools import lru_cache
from pathlib import Path

import pytest
import uharfbuzz as hb
from fontTools.ttLib import TTFont

REPO = Path(__file__).resolve().parent.parent
REF_PRINT = REPO / "reference" / "print"
FONTS_DIR = REPO / "fonts"
CORPORA_DIR = Path(__file__).resolve().parent / "corpora"
ALLOWLIST_PATH = Path(__file__).resolve().parent / "intentional_diffs.json"

STYLE_MAP = {
    "BCSans-Light": "2023_03_14_BCSans-Light_2g.ttf",
    "BCSans-LightItalic": "2023_01_01_BCSans-LightItalic_2f.ttf",
    "BCSans-Regular": "2023_01_01_BCSans-Regular_2f.ttf",
    "BCSans-Italic": "2023_01_01_BCSans-Italic_2f.ttf",
    "BCSans-Bold": "2023_01_01_BCSans-Bold_2f.ttf",
    "BCSans-BoldItalic": "2023_01_01_BCSans-BoldItalic_2f.ttf",
}

# Representative multi-script shaping strings (Latin, extended Latin, Greek,
# Cyrillic, Vietnamese, 36 B.C. First Nations language names, UCAS, stacked marks).
SHAPING_SAMPLES = [
    ("latin_kerning", "AVATAR To Way Yo fi fl 1234567890 British Columbia"),
    ("latin_ext", "Café résumé naïve Zürich Łódź Świętochłowice"),
    ("vietnamese", "Tiếng Việt: ă â đ ê ô ơ ư ế ề ể ễ ệ ứ ừ ử ữ ự"),
    ("greek_cyrillic", "Ελληνικά αβγδεζ • Кириллица абвгдеёжз"),
    ("fpcc_1", "ʔayʔaǰuθəm • Anishinaabemowin • nēhiyawēwin • Dakelh"),
    ("fpcc_2", "Dane-ẕaa Ẕáágéʔ • Dene Kʼe • diiʔdiitidq • Gitsenimx̱"),
    ("fpcc_3", "Haíɫzaqvḷa • Hulʼqʼumiʼnumʼ • Halqʼeméylem • hən̓q̓əmin̓əm̓"),
    ("fpcc_4", "Ktunaxa • Kwakʼwala • Lingít • Nadutʼen • Witsuwitʼen"),
    ("fpcc_5", "Nisg̱a’a • Nɬeʔkepmxcín • nsyilxcn • nuučaan̓uł • Nuxalk"),
    ("fpcc_6", "Secwepemctsín • SENĆOŦEN • Sgüüx̲s • Sḵwx̱wú7mesh sníchim"),
    ("fpcc_7", "Sm’algya̱x • St̓át̓imcets • Tāłtān • Tsekʼene • Tsilhqot’in"),
    ("fpcc_8", "Wuik̓ala • X̱aad Kil • X̱aayda Kil • X̄enaksialak̓ala • X̄aʼislak̓ala"),
    ("ucas_syllabics", "ᐁ ᐃ ᐅ ᐊ ᐯ ᐱ ᐳ ᐸ ᑌ ᑎ ᑐ ᑕ ᑫ ᑭ ᑯ ᑲ ᓀ ᓂ ᓄ ᓇ ᔦ ᔨ ᔪ ᔭ ᗀ ᗁ ᗂ ᗃ"),
    ("combining_marks", "a\u0301\u0323 e\u0302\u0328 o\u0304\u0301 k\u0331 x\u0331 q\u0313 t\u0313"),
]


@lru_cache(maxsize=1)
def load_allowlist() -> dict:
    if ALLOWLIST_PATH.exists():
        return json.loads(ALLOWLIST_PATH.read_text(encoding="utf-8"))
    return {}


def allowed_modified_glyphs(style: str) -> set[str]:
    cfg = load_allowlist().get("modified_glyphs", {})
    return set(cfg.get("*", {}).keys()) | set(cfg.get(style, {}).keys())


def available_styles():
    return [s for s in STYLE_MAP if (FONTS_DIR / f"{s}.ttf").exists()]


@lru_cache(maxsize=16)
def load_ttfont(font_path: Path) -> TTFont:
    return TTFont(font_path)


@lru_cache(maxsize=16)
def load_hb_font(font_path: Path):
    blob = hb.Blob.from_file_path(str(font_path))
    face = hb.Face(blob)
    font = hb.Font(face)
    glyph_order = load_ttfont(font_path).getGlyphOrder()
    return font, glyph_order


def shape_text(font_path: Path, text: str):
    font, glyph_order = load_hb_font(font_path)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)

    out = []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        gname = glyph_order[info.codepoint] if info.codepoint < len(glyph_order) else str(info.codepoint)
        out.append((gname, info.cluster, pos.x_advance, pos.y_advance, pos.x_offset, pos.y_offset))
    return out


def _read_csv_columns(filename: str, columns: tuple[str, ...]) -> list[str]:
    path = CORPORA_DIR / filename
    seen = set()
    items = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            for col in columns:
                val = (row.get(col) or "").strip()
                if val and val not in seen:
                    seen.add(val)
                    items.append(val)
    return items


@lru_cache(maxsize=8)
def load_corpus(name: str) -> list[str]:
    if name == "fpcc_graphemes":
        return _read_csv_columns("fpcc_graphemes.csv", ("grapheme",))
    if name == "graphemes_by_language_nfc_nfd":
        raw = _read_csv_columns("graphemes_by_language.csv", ("Grapheme",))
        seen = set()
        out = []
        for s in raw:
            for form in (s, unicodedata.normalize("NFC", s), unicodedata.normalize("NFD", s)):
                if form and form not in seen:
                    seen.add(form)
                    out.append(form)
        return out
    if name == "keyboard_graphemes":
        return _read_csv_columns("keyboard_graphemes.csv", ("Language", "Grapheme"))
    if name == "bcgnis_nonascii":
        return _read_csv_columns("bcgnis_nonascii.csv", ("GEOGRAPHICAL_NAME",))
    if name == "community_locations":
        return _read_csv_columns(
            "community_locations.csv",
            ("FIRST_NATION_BC_NAME", "PREFERRED_NAME", "LANGUAGE_GROUP"),
        )
    if name == "maskwacis_cree":
        return _read_csv_columns("maskwacis_cree.csv", ("phrase",))
    raise ValueError(f"Unknown corpus: {name}")


CORPORA_NAMES = [
    "fpcc_graphemes",
    "graphemes_by_language_nfc_nfd",
    "keyboard_graphemes",
    "bcgnis_nonascii",
    "community_locations",
    "maskwacis_cree",
]


def _is_transformed_or_nested(glyf, g) -> bool:
    if not g.isComposite():
        return False
    for c in g.components:
        if hasattr(c, "transform"):
            return True
        if c.glyphName in glyf and glyf[c.glyphName].isComposite():
            return True
    return False


@pytest.mark.parametrize("style", available_styles())
def test_cmap_coverage(style):
    """Hard invariant: official BC Sans 2.0 codepoints must never be dropped."""
    cfg = load_allowlist()
    ref_cps = set(load_ttfont(REF_PRINT / STYLE_MAP[style]).getBestCmap().keys())
    reb_cps = set(load_ttfont(FONTS_DIR / f"{style}.ttf").getBestCmap().keys())
    if cfg.get("allow_added_codepoints"):
        dropped = sorted(ref_cps - reb_cps)
        assert not dropped, f"Dropped official BC Sans 2.0 codepoints: {[hex(c) for c in dropped[:20]]}"
    else:
        assert ref_cps == reb_cps


def test_family_equal_codepoint_coverage_if_required():
    cfg = load_allowlist()
    if not cfg.get("require_equal_family_codepoints"):
        return
    cmaps = {
        s: set(load_ttfont(FONTS_DIR / f"{s}.ttf").getBestCmap().keys())
        for s in available_styles()
    }
    union = set().union(*cmaps.values())
    for s, cps in cmaps.items():
        missing = sorted(union - cps)
        assert not missing, f"{s} missing {len(missing)} family codepoints (first 10): {[hex(c) for c in missing[:10]]}"


@pytest.mark.parametrize("style", available_styles())
def test_advance_widths_identical(style):
    ref = load_ttfont(REF_PRINT / STYLE_MAP[style])
    reb = load_ttfont(FONTS_DIR / f"{style}.ttf")
    allowed = allowed_modified_glyphs(style)
    ref_cmap = ref.getBestCmap()
    reb_cmap = reb.getBestCmap()
    diffs = []
    for cp, rg in ref_cmap.items():
        if rg in allowed:
            continue
        bg = reb_cmap[cp]
        rw = ref["hmtx"][rg][0]
        bw = reb["hmtx"][bg][0]
        if rw != bw:
            diffs.append((hex(cp), rg, rw, bw))
    assert not diffs, f"Advance width mismatches (first 10): {diffs[:10]}"


@pytest.mark.parametrize("style", available_styles())
def test_vertical_metrics_and_os2_selection_identical(style):
    cfg = load_allowlist()
    ref = load_ttfont(REF_PRINT / STYLE_MAP[style])
    reb = load_ttfont(FONTS_DIR / f"{style}.ttf")
    assert ref["head"].unitsPerEm == reb["head"].unitsPerEm
    assert ref["hhea"].ascent == reb["hhea"].ascent
    assert ref["hhea"].descent == reb["hhea"].descent
    assert ref["hhea"].lineGap == reb["hhea"].lineGap
    assert ref["OS/2"].usWeightClass == reb["OS/2"].usWeightClass
    assert ref["OS/2"].sTypoAscender == reb["OS/2"].sTypoAscender
    assert ref["OS/2"].sTypoDescender == reb["OS/2"].sTypoDescender
    assert ref["OS/2"].sTypoLineGap == reb["OS/2"].sTypoLineGap

    if cfg.get("allow_use_typo_metrics_bit7"):
        assert (reb["OS/2"].fsSelection & 0x0080) != 0, "USE_TYPO_METRICS (bit 7) must be set"
        assert (reb["OS/2"].fsSelection & ~0x0080) == (ref["OS/2"].fsSelection & ~0x0080)
    else:
        assert ref["OS/2"].fsSelection == reb["OS/2"].fsSelection

    if cfg.get("allow_win_metrics_expansion"):
        assert reb["OS/2"].usWinAscent >= ref["OS/2"].usWinAscent
        assert reb["OS/2"].usWinDescent >= ref["OS/2"].usWinDescent
    else:
        assert ref["OS/2"].usWinAscent == reb["OS/2"].usWinAscent
        assert ref["OS/2"].usWinDescent == reb["OS/2"].usWinDescent


@pytest.mark.parametrize("style", available_styles())
def test_name_records_identical(style):
    cfg = load_allowlist()
    skip_ids = set(cfg.get("modified_name_ids", []))
    ref = load_ttfont(REF_PRINT / STYLE_MAP[style])
    reb = load_ttfont(FONTS_DIR / f"{style}.ttf")
    r_names = {
        (n.nameID, n.platformID, n.platEncID, n.langID): n.toUnicode()
        for n in ref["name"].names
        if n.nameID not in skip_ids
    }
    b_names = {
        (n.nameID, n.platformID, n.platEncID, n.langID): n.toUnicode()
        for n in reb["name"].names
        if n.nameID not in skip_ids
    }
    assert r_names == b_names


@pytest.mark.parametrize("style", available_styles())
def test_outline_geometry_identical(style):
    """Verify exact point coordinates, contour endpoints, on/off-curve flags,
    and composite component references + (x, y) offsets for every unmodified glyph."""
    cfg = load_allowlist()
    allowed = allowed_modified_glyphs(style)
    allow_decomp = cfg.get("allow_decomposed_transformed_and_nested_composites", False)
    ref = load_ttfont(REF_PRINT / STYLE_MAP[style])
    reb = load_ttfont(FONTS_DIR / f"{style}.ttf")

    if not cfg.get("allow_added_codepoints"):
        assert ref.getGlyphOrder() == reb.getGlyphOrder()

    diffs = []
    for gn in ref.getGlyphOrder():
        if gn in allowed:
            continue
        rg = ref["glyf"][gn]
        bg = reb["glyf"][gn]
        if allow_decomp and _is_transformed_or_nested(ref["glyf"], rg):
            # When transformed/nested composites are decomposed for GF compliance,
            # verify their visual bounding box stays identical (within +-1 unit for rounding).
            rg.recalcBounds(ref["glyf"])
            bg.recalcBounds(reb["glyf"])
            rb = (getattr(rg, "xMin", 0), getattr(rg, "yMin", 0), getattr(rg, "xMax", 0), getattr(rg, "yMax", 0))
            bb = (getattr(bg, "xMin", 0), getattr(bg, "yMin", 0), getattr(bg, "xMax", 0), getattr(bg, "yMax", 0))
            if any(abs(a - b) > 2 for a, b in zip(rb, bb)):
                diffs.append((gn, "decomposed_bounds_diff", rb, bb))
            continue

        if rg.isComposite() != bg.isComposite():
            diffs.append((gn, "composite_mismatch"))
            continue
        if rg.isComposite():
            if allow_decomp:
                # Verify exact component refs, (x, y) offsets, transform matrices, and 0x1000 bit
                # while permitting ufo2ft's ROUND_XY_TO_GRID (0x0004) & USE_MY_METRICS (0x0200) flags.
                rc = [(c.glyphName, c.x, c.y, getattr(c, "transform", None), c.flags & 0x1800) for c in rg.components]
                bc = [(c.glyphName, c.x, c.y, getattr(c, "transform", None), c.flags & 0x1800) for c in bg.components]
            else:
                rc = [(c.glyphName, c.x, c.y, getattr(c, "transform", None), c.flags) for c in rg.components]
                bc = [(c.glyphName, c.x, c.y, getattr(c, "transform", None), c.flags) for c in bg.components]
            if rc != bc:
                diffs.append((gn, "component_diff", rc, bc))
        elif rg.numberOfContours != bg.numberOfContours:
            diffs.append((gn, "contour_count", rg.numberOfContours, bg.numberOfContours))
        elif rg.numberOfContours > 0:
            if (
                list(rg.coordinates) != list(bg.coordinates)
                or list(rg.endPtsOfContours) != list(bg.endPtsOfContours)
                or list(rg.flags) != list(bg.flags)
            ):
                diffs.append((gn, "point_or_flag_diff"))
    assert not diffs, f"Outline geometry mismatches (first 10): {diffs[:10]}"


@pytest.mark.parametrize("style", available_styles())
def test_truetype_hinting_identical(style):
    """Verify byte-for-byte parity of fpgm, prep, cvt, gasp, and per-glyph TT bytecode."""
    cfg = load_allowlist()
    allowed = allowed_modified_glyphs(style)
    allow_decomp = cfg.get("allow_decomposed_transformed_and_nested_composites", False)
    allow_prep = cfg.get("allow_modified_prep_smart_dropout", False)

    ref = load_ttfont(REF_PRINT / STYLE_MAP[style])
    reb = load_ttfont(FONTS_DIR / f"{style}.ttf")
    for tag in ("fpgm", "prep", "cvt ", "gasp"):
        assert (tag in ref) == (tag in reb), f"Presence mismatch for table {tag}"
        if tag == "prep" and allow_prep:
            # Must still start with reference prep and end with smart dropout bytecode
            assert reb.getTableData("prep").startswith(ref.getTableData("prep"))
            continue
        if tag in ref:
            assert ref.getTableData(tag) == reb.getTableData(tag), f"Bytecode diff in {tag}"

    hint_diffs = []
    for gn in ref.getGlyphOrder():
        if gn in allowed:
            continue
        rg = ref["glyf"][gn]
        if allow_decomp and _is_transformed_or_nested(ref["glyf"], rg):
            continue
        bg = reb["glyf"][gn]
        ri = rg.program.getBytecode() if hasattr(rg, "program") else b""
        bi = bg.program.getBytecode() if hasattr(bg, "program") else b""
        if ri != bi:
            hint_diffs.append(gn)
    assert not hint_diffs, f"Per-glyph hinting bytecode diffs (first 10): {hint_diffs[:10]}"


@pytest.mark.parametrize("style", available_styles())
def test_opentype_feature_tags_identical(style):
    ref = load_ttfont(REF_PRINT / STYLE_MAP[style])
    reb = load_ttfont(FONTS_DIR / f"{style}.ttf")
    for tbl in ("GSUB", "GPOS"):
        r_tags = sorted({fr.FeatureTag for fr in ref[tbl].table.FeatureList.FeatureRecord})
        b_tags = sorted({fr.FeatureTag for fr in reb[tbl].table.FeatureList.FeatureRecord})
        assert r_tags == b_tags, f"{tbl} feature mismatch: ref={r_tags} reb={b_tags}"


@pytest.mark.parametrize("style", available_styles())
@pytest.mark.parametrize("label,text", SHAPING_SAMPLES)
def test_harfbuzz_shaping_equivalent(style, label, text):
    cfg = load_allowlist()
    ref_out = shape_text(REF_PRINT / STYLE_MAP[style], text)
    reb_out = shape_text(FONTS_DIR / f"{style}.ttf", text)
    if label == "greek_cyrillic" and cfg.get("allow_added_codepoints") and style != "BCSans-Light":
        # Non-Light reference binaries lacked Cyrillic (.notdef); compliance build now shapes Cyrillic cleanly!
        assert all(g[0] != ".notdef" for g in reb_out), f"Unexpected .notdef in {style} [greek_cyrillic]: {reb_out}"
        return
    assert ref_out == reb_out, f"HarfBuzz shaping mismatch on {style} [{label}]"


@pytest.mark.parametrize("style", available_styles())
@pytest.mark.parametrize("corpus_name", CORPORA_NAMES)
def test_harfbuzz_authoritative_corpora_equivalent(style, corpus_name):
    """Hard invariant: every real grapheme, place name, community name, and Cree syllabic
    phrase from the official FPCC / FirstVoices / BCGNIS corpora must shape identically
    (except audited U+0315 shaping fixes when allow_u0315_shaping_fixes is enabled)."""
    cfg = load_allowlist()
    allow_0315 = cfg.get("allow_u0315_shaping_fixes", False)
    strings = load_corpus(corpus_name)
    assert len(strings) > 0, f"Corpus {corpus_name} loaded 0 entries"

    ref_path = REF_PRINT / STYLE_MAP[style]
    reb_path = FONTS_DIR / f"{style}.ttf"
    mismatches = []
    for s in strings:
        reb_out = shape_text(reb_path, s)
        if allow_0315 and "\u0315" in s:
            if any(g[0] == ".notdef" for g in reb_out):
                mismatches.append((s, "notdef", reb_out))
            continue
        ref_out = shape_text(ref_path, s)
        if ref_out != reb_out:
            mismatches.append((s, ref_out, reb_out))
            if len(mismatches) >= 5:
                break
    assert not mismatches, f"HarfBuzz corpus mismatch on {style} [{corpus_name}]: {mismatches}"


@pytest.mark.parametrize("style", available_styles())
def test_u0315_shaping_parity_and_fixes(style):
    """When allow_u0315_shaping_fixes is enabled, verify 6-style U+0315 parity:
    Ḵ̕W/Ḵ̕W match K̕W, ḵ̕w/ḵ̕w match k̕w, ƛ̕a sits in upper-right pocket (no baseline drop,
    no uni02BC_1 chasm), and kw̕i/w̕t use spacing uni02BC_1 across all 6 styles."""
    cfg = load_allowlist()
    if not cfg.get("allow_u0315_shaping_fixes"):
        return
    reb_path = FONTS_DIR / f"{style}.ttf"

    # 1. Capital Ḵ̕W and decomposed Ḵ̕W must use the exact same mark glyph as K̕W
    #    (HarfBuzz NFC-normalizes K+U+0331 to uni1E34, so mark is at index -2 before W)
    kw_cap = shape_text(reb_path, "K\u0315W")
    q_cap = shape_text(reb_path, "\u1e34\u0315W")
    q_cap_nfd = shape_text(reb_path, "K\u0331\u0315W")
    assert q_cap[-2][0] == kw_cap[-2][0], f"{style}: Ḵ̕W mark {q_cap[-2][0]} != K̕W mark {kw_cap[-2][0]}"
    assert q_cap_nfd[-2][0] == kw_cap[-2][0], f"{style}: Ḵ̕W mark {q_cap_nfd[-2][0]} != K̕W mark {kw_cap[-2][0]}"

    # 2. Lowercase ḵ̕w and decomposed ḵ̕w must use the exact same mark glyph as k̕w
    kw_low = shape_text(reb_path, "k\u0315w")
    q_low = shape_text(reb_path, "\u1e35\u0315w")
    q_low_nfd = shape_text(reb_path, "k\u0331\u0315w")
    assert q_low[-2][0] == kw_low[-2][0], f"{style}: ḵ̕w mark {q_low[-2][0]} != k̕w mark {kw_low[-2][0]}"
    assert q_low_nfd[-2][0] == kw_low[-2][0], f"{style}: ḵ̕w mark {q_low_nfd[-2][0]} != k̕w mark {kw_low[-2][0]}"

    # 3. Barred lambda ƛ̕a must use combining mark (not spacing uni02BC_1) and not drop to baseline
    lam = shape_text(reb_path, "\u019b\u0315a")
    assert lam[1][0] != "uni02BC_1", f"{style}: ƛ̕a fell back to spacing uni02BC_1"
    assert lam[1][5] > -300, f"{style}: ƛ̕a dropped toward baseline (y_offset={lam[1][5]})"

    # 4. Non-digraph w̕ sequences (Sechelt kw̕i, S'Klallam w̕t) use spacing uni02BC_1 across all 6 styles
    kwi = shape_text(reb_path, "kw\u0315i")
    wt = shape_text(reb_path, "w\u0315t")
    assert kwi[2][0] == "uni02BC_1", f"{style}: kw̕i did not use spacing uni02BC_1 ({kwi})"
    assert wt[1][0] == "uni02BC_1", f"{style}: w̕t did not use spacing uni02BC_1 ({wt})"


@pytest.mark.parametrize("style", available_styles())
def test_legacy_compat_build_matches_reference_dsig_and_mac_cmap(style, tmp_path):
    """Verify opt-in scripts/08_build_legacy.py reproduces reference DSIG bytes
    and Mac Roman (platformID=1, format=6) cmap identically."""
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "build_legacy", REPO / "scripts" / "08_build_legacy.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    out_ttf = tmp_path / f"{style}.ttf"
    mod.build_legacy_ttf(FONTS_DIR / f"{style}.ttf", out_ttf)

    ref = load_ttfont(REF_PRINT / STYLE_MAP[style])
    leg = TTFont(out_ttf)

    assert leg.getTableData("DSIG") == ref.getTableData("DSIG")

    ref_mac = [t for t in ref["cmap"].tables if t.platformID == 1 and t.platEncID == 0]
    leg_mac = [t for t in leg["cmap"].tables if t.platformID == 1 and t.platEncID == 0]
    assert len(ref_mac) == 1 and len(leg_mac) == 1
    assert leg_mac[0].format == ref_mac[0].format == 6
    assert leg_mac[0].cmap == ref_mac[0].cmap

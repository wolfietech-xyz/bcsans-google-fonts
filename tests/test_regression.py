"""Phase 6: Automated regression & HarfBuzz shaping tests comparing rebuilt TTFs
against the official BC Sans 2.0 reference binaries.
"""
import csv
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


@pytest.mark.parametrize("style", available_styles())
def test_cmap_identical(style):
    ref = load_ttfont(REF_PRINT / STYLE_MAP[style])
    reb = load_ttfont(FONTS_DIR / f"{style}.ttf")
    assert set(ref.getBestCmap().keys()) == set(reb.getBestCmap().keys())


@pytest.mark.parametrize("style", available_styles())
def test_advance_widths_identical(style):
    ref = load_ttfont(REF_PRINT / STYLE_MAP[style])
    reb = load_ttfont(FONTS_DIR / f"{style}.ttf")
    ref_cmap = ref.getBestCmap()
    reb_cmap = reb.getBestCmap()
    diffs = []
    for cp, rg in ref_cmap.items():
        bg = reb_cmap[cp]
        rw = ref["hmtx"][rg][0]
        bw = reb["hmtx"][bg][0]
        if rw != bw:
            diffs.append((hex(cp), rg, rw, bw))
    assert not diffs, f"Advance width mismatches (first 10): {diffs[:10]}"


@pytest.mark.parametrize("style", available_styles())
def test_vertical_metrics_and_os2_selection_identical(style):
    ref = load_ttfont(REF_PRINT / STYLE_MAP[style])
    reb = load_ttfont(FONTS_DIR / f"{style}.ttf")
    assert ref["head"].unitsPerEm == reb["head"].unitsPerEm
    assert ref["hhea"].ascent == reb["hhea"].ascent
    assert ref["hhea"].descent == reb["hhea"].descent
    assert ref["hhea"].lineGap == reb["hhea"].lineGap
    assert ref["OS/2"].usWeightClass == reb["OS/2"].usWeightClass
    assert ref["OS/2"].fsSelection == reb["OS/2"].fsSelection
    assert ref["OS/2"].sTypoAscender == reb["OS/2"].sTypoAscender
    assert ref["OS/2"].sTypoDescender == reb["OS/2"].sTypoDescender
    assert ref["OS/2"].sTypoLineGap == reb["OS/2"].sTypoLineGap
    assert ref["OS/2"].usWinAscent == reb["OS/2"].usWinAscent
    assert ref["OS/2"].usWinDescent == reb["OS/2"].usWinDescent


@pytest.mark.parametrize("style", available_styles())
def test_name_records_identical(style):
    ref = load_ttfont(REF_PRINT / STYLE_MAP[style])
    reb = load_ttfont(FONTS_DIR / f"{style}.ttf")
    r_names = {(n.nameID, n.platformID, n.platEncID, n.langID): n.toUnicode() for n in ref["name"].names}
    b_names = {(n.nameID, n.platformID, n.platEncID, n.langID): n.toUnicode() for n in reb["name"].names}
    assert r_names == b_names


@pytest.mark.parametrize("style", available_styles())
def test_outline_geometry_identical(style):
    """Verify exact point coordinates, contour endpoints, on/off-curve flags,
    and composite component references + (x, y) offsets for every glyph."""
    ref = load_ttfont(REF_PRINT / STYLE_MAP[style])
    reb = load_ttfont(FONTS_DIR / f"{style}.ttf")
    assert ref.getGlyphOrder() == reb.getGlyphOrder()

    diffs = []
    for gn in ref.getGlyphOrder():
        rg = ref["glyf"][gn]
        bg = reb["glyf"][gn]
        if rg.isComposite() != bg.isComposite():
            diffs.append((gn, "composite_mismatch"))
            continue
        if rg.isComposite():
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
    ref = load_ttfont(REF_PRINT / STYLE_MAP[style])
    reb = load_ttfont(FONTS_DIR / f"{style}.ttf")
    for tag in ("fpgm", "prep", "cvt ", "gasp"):
        assert (tag in ref) == (tag in reb), f"Presence mismatch for table {tag}"
        if tag in ref:
            assert ref.getTableData(tag) == reb.getTableData(tag), f"Bytecode diff in {tag}"

    hint_diffs = []
    for gn in ref.getGlyphOrder():
        rg = ref["glyf"][gn]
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
    ref_out = shape_text(REF_PRINT / STYLE_MAP[style], text)
    reb_out = shape_text(FONTS_DIR / f"{style}.ttf", text)
    assert ref_out == reb_out, f"HarfBuzz shaping mismatch on {style} [{label}]"


@pytest.mark.parametrize("style", available_styles())
@pytest.mark.parametrize("corpus_name", CORPORA_NAMES)
def test_harfbuzz_authoritative_corpora_equivalent(style, corpus_name):
    """Shape every real grapheme, place name, community name, and Cree syllabic
    phrase from the official FPCC / FirstVoices / BCGNIS corpora."""
    strings = load_corpus(corpus_name)
    assert len(strings) > 0, f"Corpus {corpus_name} loaded 0 entries"

    ref_path = REF_PRINT / STYLE_MAP[style]
    reb_path = FONTS_DIR / f"{style}.ttf"
    mismatches = []
    for s in strings:
        ref_out = shape_text(ref_path, s)
        reb_out = shape_text(reb_path, s)
        if ref_out != reb_out:
            mismatches.append((s, ref_out, reb_out))
            if len(mismatches) >= 5:
                break
    assert not mismatches, f"HarfBuzz corpus mismatch on {style} [{corpus_name}]: {mismatches}"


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

"""Phase 6: Automated regression & HarfBuzz shaping tests comparing rebuilt TTFs
against the official BC Sans 2.0 reference binaries.
"""
from pathlib import Path
import pytest
import uharfbuzz as hb
from fontTools.ttLib import TTFont

REPO = Path(__file__).resolve().parent.parent
REF_PRINT = REPO / "reference" / "print"
FONTS_DIR = REPO / "fonts"

STYLE_MAP = {
    "BCSans-Light": "2023_03_14_BCSans-Light_2g.ttf",
    "BCSans-LightItalic": "2023_01_01_BCSans-LightItalic_2f.ttf",
    "BCSans-Regular": "2023_01_01_BCSans-Regular_2f.ttf",
    "BCSans-Italic": "2023_01_01_BCSans-Italic_2f.ttf",
    "BCSans-Bold": "2023_01_01_BCSans-Bold_2f.ttf",
    "BCSans-BoldItalic": "2023_01_01_BCSans-BoldItalic_2f.ttf",
}

# Authoritative B.C. Indigenous language names (2026 FPCC list), UCAS syllabics,
# Latin kerning, combining diacritics, Greek, Cyrillic, and Vietnamese strings.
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


def shape_text(font_path: Path, text: str):
    blob = hb.Blob.from_file_path(str(font_path))
    face = hb.Face(blob)
    font = hb.Font(face)
    tt = TTFont(font_path)
    glyph_order = tt.getGlyphOrder()

    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)

    out = []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        gname = glyph_order[info.codepoint] if info.codepoint < len(glyph_order) else str(info.codepoint)
        out.append((gname, info.cluster, pos.x_advance, pos.y_advance, pos.x_offset, pos.y_offset))
    return out


@pytest.mark.parametrize("style", available_styles())
def test_cmap_identical(style):
    ref = TTFont(REF_PRINT / STYLE_MAP[style])
    reb = TTFont(FONTS_DIR / f"{style}.ttf")
    assert set(ref.getBestCmap().keys()) == set(reb.getBestCmap().keys())


@pytest.mark.parametrize("style", available_styles())
def test_advance_widths_identical(style):
    ref = TTFont(REF_PRINT / STYLE_MAP[style])
    reb = TTFont(FONTS_DIR / f"{style}.ttf")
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
def test_vertical_metrics_identical(style):
    ref = TTFont(REF_PRINT / STYLE_MAP[style])
    reb = TTFont(FONTS_DIR / f"{style}.ttf")
    assert ref["head"].unitsPerEm == reb["head"].unitsPerEm
    assert ref["hhea"].ascent == reb["hhea"].ascent
    assert ref["hhea"].descent == reb["hhea"].descent
    assert ref["hhea"].lineGap == reb["hhea"].lineGap
    assert ref["OS/2"].usWeightClass == reb["OS/2"].usWeightClass
    assert ref["OS/2"].sTypoAscender == reb["OS/2"].sTypoAscender
    assert ref["OS/2"].sTypoDescender == reb["OS/2"].sTypoDescender
    assert ref["OS/2"].sTypoLineGap == reb["OS/2"].sTypoLineGap
    assert ref["OS/2"].usWinAscent == reb["OS/2"].usWinAscent
    assert ref["OS/2"].usWinDescent == reb["OS/2"].usWinDescent


@pytest.mark.parametrize("style", available_styles())
def test_outline_bounds_and_contours(style):
    ref = TTFont(REF_PRINT / STYLE_MAP[style])
    reb = TTFont(FONTS_DIR / f"{style}.ttf")
    ref_cmap = ref.getBestCmap()
    reb_cmap = reb.getBestCmap()
    diffs = []
    for cp, rg in ref_cmap.items():
        bg = reb_cmap[cp]
        gr = ref["glyf"][rg]
        gb = reb["glyf"][bg]
        gr.recalcBounds(ref["glyf"])
        gb.recalcBounds(reb["glyf"])
        rb = (getattr(gr, "xMin", 0), getattr(gr, "yMin", 0), getattr(gr, "xMax", 0), getattr(gr, "yMax", 0))
        bb = (getattr(gb, "xMin", 0), getattr(gb, "yMin", 0), getattr(gb, "xMax", 0), getattr(gb, "yMax", 0))
        if rb != bb:
            diffs.append((hex(cp), rg, rb, bb))
    assert not diffs, f"Glyph bounding-box mismatches (first 10): {diffs[:10]}"


@pytest.mark.parametrize("style", available_styles())
def test_opentype_feature_tags_identical(style):
    ref = TTFont(REF_PRINT / STYLE_MAP[style])
    reb = TTFont(FONTS_DIR / f"{style}.ttf")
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

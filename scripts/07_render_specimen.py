"""Render a HarfBuzz-shaped PNG specimen image (`documentation/bcsans-specimen.png`)
directly from the rebuilt BC Sans 2.1 (v2.101) TTF files using uharfbuzz + fontTools SVGPathPen
+ resvg, ensuring accurate OpenType GSUB/GPOS shaping across all 6 weights & styles for
B.C. Indigenous languages, UCAS, weight-matched Nattilik Extended-A, and multilingual scripts.
"""
import subprocess
from pathlib import Path
import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

REPO = Path(__file__).resolve().parent.parent
FONTS_DIR = REPO / "fonts"
DOC_DIR = REPO / "documentation"


def render_line_svg(ttf_path: Path, text: str, x: float, y: float, size_px: float, fill: str) -> str:
    tt = TTFont(ttf_path)
    upem = tt["head"].unitsPerEm
    scale = size_px / upem
    gset = tt.getGlyphSet()
    gorder = tt.getGlyphOrder()

    blob = hb.Blob.from_file_path(str(ttf_path))
    font = hb.Font(hb.Face(blob))
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)

    paths = []
    cx = x
    cy = y
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        gname = gorder[info.codepoint]
        gx = cx + pos.x_offset * scale
        gy = cy - pos.y_offset * scale
        svg_pen = SVGPathPen(gset)
        tpen = TransformPen(svg_pen, (scale, 0, 0, -scale, gx, gy))
        gset[gname].draw(tpen)
        d = svg_pen.getCommands()
        if d:
            paths.append(f'<path d="{d}" fill="{fill}"/>')
        cx += pos.x_advance * scale
        cy -= pos.y_advance * scale
    return "\n".join(paths)


def main() -> None:
    DOC_DIR.mkdir(parents=True, exist_ok=True)
    w, h = 1600, 1490
    reg = FONTS_DIR / "BCSans-Regular.ttf"
    bold = FONTS_DIR / "BCSans-Bold.ttf"
    ital = FONTS_DIR / "BCSans-Italic.ttf"
    b_ital = FONTS_DIR / "BCSans-BoldItalic.ttf"
    light = FONTS_DIR / "BCSans-Light.ttf"
    l_ital = FONTS_DIR / "BCSans-LightItalic.ttf"

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        f'<rect width="{w}" height="{h}" fill="#FFFFFF"/>',
        f'<rect x="0" y="0" width="{w}" height="14" fill="#003366"/>',
        f'<rect x="0" y="14" width="{w}" height="5" fill="#FCBA19"/>',
    ]

    # Header
    parts.append(render_line_svg(bold, "BC Sans 2.1", 72, 114, 72, "#003366"))
    parts.append(render_line_svg(
        reg,
        "Google Fonts–Compliant Sources (v2.101)  •  SIL Open Font License 1.1  •  6 Static Styles",
        74, 156, 22, "#474543",
    ))
    parts.append(f'<line x1="72" y1="180" x2="{w - 72}" y2="180" stroke="#E0DDD8" stroke-width="2"/>')

    # 1. Six styles showcase
    styles = [
        ("Light 300", light, "British Columbia — Open, accessible public-service typography"),
        ("Light Italic 300", l_ital, "British Columbia — Open, accessible public-service typography"),
        ("Regular 400", reg, "British Columbia — Open, accessible public-service typography"),
        ("Italic 400", ital, "British Columbia — Open, accessible public-service typography"),
        ("Bold 700", bold, "British Columbia — Open, accessible public-service typography"),
        ("Bold Italic 700", b_ital, "British Columbia — Open, accessible public-service typography"),
    ]
    y = 232
    for label, font_path, sample in styles:
        parts.append(render_line_svg(reg, label, 72, y, 18, "#6C6A68"))
        parts.append(render_line_svg(font_path, sample, 250, y, 27, "#2D2D2D"))
        y += 48

    parts.append(f'<line x1="72" y1="{y - 10}" x2="{w - 72}" y2="{y - 10}" stroke="#E0DDD8" stroke-width="2"/>')

    # 2. Indigenous languages of B.C. across all 6 styles (HarfBuzz-shaped)
    y += 34
    parts.append(render_line_svg(bold, "INDIGENOUS LANGUAGES OF BRITISH COLUMBIA — ALL 6 STYLES (HARFBUZZ-SHAPED)", 72, y, 16, "#003366"))
    y += 46
    indig_rows = [
        ("Light 300", light, "SENĆOŦEN  •  Sḵwx̱wú7mesh sníchim  •  hən̓q̓əmin̓əm̓  •  St̓át̓imcets"),
        ("Light Italic 300", l_ital, "Nɬeʔkepmxcín  •  nuučaan̓uł  •  Haíɫzaqvḷa  •  X̱aad Kil  •  Gitsenimx̱"),
        ("Regular 400", reg, "SENĆOŦEN  •  Sḵwx̱wú7mesh sníchim  •  hən̓q̓əmin̓əm̓  •  St̓át̓imcets"),
        ("Italic 400", ital, "Dakelh (ᑕᗸᒡ)  •  Dane-ẕaa Ẕáágéʔ  •  Lək̓ʷəŋən  •  nēhiyawēwin"),
        ("Bold 700", bold, "Nɬeʔkepmxcín  •  nuučaan̓uł  •  Haíɫzaqvḷa  •  X̱aad Kil  •  Gitsenimx̱"),
        ("Bold Italic 700", b_ital, "Dakelh (ᑕᗸᒡ)  •  Dane-ẕaa Ẕáágéʔ  •  Lək̓ʷəŋən  •  č̓ k̕w t̕s t̕ł K̕ T̕"),
    ]
    for label, font_path, sample in indig_rows:
        parts.append(render_line_svg(reg, label, 72, y, 17, "#6C6A68"))
        parts.append(render_line_svg(font_path, sample, 250, y, 28, "#2D2D2D"))
        y += 50

    parts.append(f'<line x1="72" y1="{y - 8}" x2="{w - 72}" y2="{y - 8}" stroke="#E0DDD8" stroke-width="2"/>')

    # 3. Unified Canadian Aboriginal Syllabics & weight-matched Nattilik Extended-A across styles
    y += 34
    parts.append(render_line_svg(bold, "UNIFIED CANADIAN ABORIGINAL SYLLABICS & NATTILIK EXTENDED-A (U+11AB0–11ABF)", 72, y, 16, "#003366"))
    y += 46
    ucas_rows = [
        ("Light 300", light, "ᐁ ᐃ ᐅ ᐊ ᐯ ᐱ ᐳ ᐸ ᑌ ᑎ ᑐ ᑕ  •  𑪰 𑪱 𑪲 𑪳 𑪴 𑪵 𑪶 𑪷 𑪸 𑪹 𑪺 𑪻 𑪼 𑪽 𑪾 𑪿"),
        ("Light Italic 300", l_ital, "ᐊᐱᐢᒋᑲᐦᑲᐦᑳᑭᓴᐠ ᑳᐦᑭᑐᐘᐠ  •  𑪰 𑪱 𑪲 𑪳 𑪴 𑪵 𑪶 𑪷 𑪸 𑪹 𑪺 𑪻 𑪼 𑪽 𑪾 𑪿"),
        ("Regular 400", reg, "ᐁ ᐃ ᐅ ᐊ ᐯ ᐱ ᐳ ᐸ ᑌ ᑎ ᑐ ᑕ  •  𑪰 𑪱 𑪲 𑪳 𑪴 𑪵 𑪶 𑪷 𑪸 𑪹 𑪺 𑪻 𑪼 𑪽 𑪾 𑪿"),
        ("Italic 400", ital, "ᐊᐱᐢᒋᑲᐦᑲᐦᑳᑭᓴᐠ ᑳᐦᑭᑐᐘᐠ  •  𑪰 𑪱 𑪲 𑪳 𑪴 𑪵 𑪶 𑪷 𑪸 𑪹 𑪺 𑪻 𑪼 𑪽 𑪾 𑪿"),
        ("Bold 700", bold, "ᐁ ᐃ ᐅ ᐊ ᐯ ᐱ ᐳ ᐸ ᑌ ᑎ ᑐ ᑕ  •  𑪰 𑪱 𑪲 𑪳 𑪴 𑪵 𑪶 𑪷 𑪸 𑪹 𑪺 𑪻 𑪼 𑪽 𑪾 𑪿"),
        ("Bold Italic 700", b_ital, "ᐊᐱᐢᒋᑲᐦᑲᐦᑳᑭᓴᐠ ᑳᐦᑭᑐᐘᐠ  •  𑪰 𑪱 𑪲 𑪳 𑪴 𑪵 𑪶 𑪷 𑪸 𑪹 𑪺 𑪻 𑪼 𑪽 𑪾 𑪿"),
    ]
    for label, font_path, sample in ucas_rows:
        parts.append(render_line_svg(reg, label, 72, y, 17, "#6C6A68"))
        parts.append(render_line_svg(font_path, sample, 250, y, 26, "#2D2D2D"))
        y += 48

    parts.append(f'<line x1="72" y1="{y - 8}" x2="{w - 72}" y2="{y - 8}" stroke="#E0DDD8" stroke-width="2"/>')

    # 4. Multilingual coverage (Latin, Vietnamese, Greek, restored Cyrillic across Regular & Bold)
    y += 34
    parts.append(render_line_svg(bold, "MULTILINGUAL COVERAGE — LATIN, VIETNAMESE, GREEK & RESTORED CYRILLIC", 72, y, 16, "#003366"))
    y += 42
    parts.append(render_line_svg(
        reg,
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ  abcdefghijklmnopqrstuvwxyz  0123456789  10 − 4 = 6",
        72, y, 23, "#474543",
    ))
    y += 40
    parts.append(render_line_svg(
        reg,
        "Français (Éé Àà Çç Œœ)  •  Tiếng Việt (ế ề ể ễ ệ)  •  Ελληνικά (αβγδεζ)  •  Кириллица (АБВГД)",
        72, y, 23, "#2D2D2D",
    ))
    y += 40
    parts.append(render_line_svg(
        bold,
        "Français (Éé Àà Çç Œœ)  •  Tiếng Việt (ế ề ể ễ ệ)  •  Ελληνικά (αβγδεζ)  •  Кириллица (АБВГД)",
        72, y, 23, "#2D2D2D",
    ))

    parts.append("</svg>")
    svg_path = DOC_DIR / "_specimen_tmp.svg"
    png_path = DOC_DIR / "bcsans-specimen.png"
    svg_path.write_text("\n".join(parts), encoding="utf-8")

    # Render SVG -> PNG via resvg_py or resvg CLI
    try:
        import resvg_py
        png_path.write_bytes(resvg_py.svg_to_bytes(svg_string="\n".join(parts)))
    except ImportError:
        subprocess.run(["resvg", str(svg_path), str(png_path)], check=True)
    svg_path.unlink(missing_ok=True)
    print(f"Wrote {png_path} ({png_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()

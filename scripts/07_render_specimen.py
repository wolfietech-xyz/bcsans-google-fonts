"""Render a HarfBuzz-shaped PNG specimen image (`documentation/bcsans-specimen.png`)
directly from the rebuilt BC Sans 2.0 TTF files using uharfbuzz + fontTools SVGPathPen
+ resvg, ensuring accurate OpenType GSUB/GPOS shaping for B.C. Indigenous languages.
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
    w, h = 1600, 960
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
    parts.append(render_line_svg(bold, "BC Sans 2.0", 72, 118, 72, "#003366"))
    parts.append(render_line_svg(
        reg,
        "Editable UFO 3 Source Reconstruction  •  SIL Open Font License 1.1  •  6 Static Styles",
        74, 160, 22, "#474543",
    ))
    parts.append(f'<line x1="72" y1="184" x2="{w - 72}" y2="184" stroke="#E0DDD8" stroke-width="2"/>')

    # Six styles showcase
    styles = [
        ("Light 300", light, "British Columbia — Open, accessible public-service typography"),
        ("Light Italic 300", l_ital, "British Columbia — Open, accessible public-service typography"),
        ("Regular 400", reg, "British Columbia — Open, accessible public-service typography"),
        ("Italic 400", ital, "British Columbia — Open, accessible public-service typography"),
        ("Bold 700", bold, "British Columbia — Open, accessible public-service typography"),
        ("Bold Italic 700", b_ital, "British Columbia — Open, accessible public-service typography"),
    ]
    y = 238
    for label, font_path, sample in styles:
        parts.append(render_line_svg(reg, label, 72, y, 18, "#6C6A68"))
        parts.append(render_line_svg(font_path, sample, 250, y, 28, "#2D2D2D"))
        y += 52

    parts.append(f'<line x1="72" y1="{y - 10}" x2="{w - 72}" y2="{y - 10}" stroke="#E0DDD8" stroke-width="2"/>')

    # Indigenous languages of B.C. (HarfBuzz-shaped)
    y += 38
    parts.append(render_line_svg(bold, "INDIGENOUS LANGUAGES OF BRITISH COLUMBIA (HARFBUZZ-SHAPED)", 72, y, 16, "#003366"))
    y += 46
    parts.append(render_line_svg(
        reg,
        "SENĆOŦEN  •  Sḵwx̱wú7mesh sníchim  •  hən̓q̓əmin̓əm̓  •  St̓át̓imcets",
        72, y, 32, "#2D2D2D",
    ))
    y += 52
    parts.append(render_line_svg(
        reg,
        "Nɬeʔkepmxcín  •  nuučaan̓uł  •  Haíɫzaqvḷa  •  X̱aad Kil  •  Gitsenimx̱",
        72, y, 32, "#2D2D2D",
    ))
    y += 52
    parts.append(render_line_svg(
        reg,
        "Dakelh (ᑕᗸᒡ)  •  Dane-ẕaa Ẕáágéʔ  •  Lək̓ʷəŋən  •  nēhiyawēwin",
        72, y, 32, "#2D2D2D",
    ))

    # Syllabics + Latin/Greek/Cyrillic/Vietnamese
    y += 56
    parts.append(render_line_svg(bold, "UNIFIED CANADIAN ABORIGINAL SYLLABICS & MULTILINGUAL COVERAGE", 72, y, 16, "#003366"))
    y += 46
    parts.append(render_line_svg(
        reg,
        "ᐁ ᐃ ᐅ ᐊ ᐯ ᐱ ᐳ ᐸ ᑌ ᑎ ᑐ ᑕ ᑫ ᑭ ᑯ ᑲ ᓀ ᓂ ᓄ ᓇ  •  ᐊᐱᐢᒋᑲᐦᑲᐦᑳᑭᓴᐠ ᑳᐦᑭᑐᐘᐠ",
        72, y, 28, "#2D2D2D",
    ))
    y += 48
    parts.append(render_line_svg(
        reg,
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ  abcdefghijklmnopqrstuvwxyz  0123456789  ¿ɐɘ",
        72, y, 24, "#474543",
    ))
    y += 40
    parts.append(render_line_svg(
        reg,
        "Français (Éé Àà Çç Œœ)  •  Tiếng Việt (ế ề ể ễ ệ)  •  Ελληνικά (αβγδεζ)",
        72, y, 24, "#474543",
    ))

    parts.append("</svg>")
    svg_path = DOC_DIR / "_specimen_tmp.svg"
    png_path = DOC_DIR / "bcsans-specimen.png"
    svg_path.write_text("\n".join(parts), encoding="utf-8")

    # Render SVG -> PNG via resvg
    subprocess.run(["resvg", str(svg_path), str(png_path)], check=True)
    svg_path.unlink(missing_ok=True)
    print(f"Wrote {png_path} ({png_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()

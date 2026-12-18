"""Phase 6: Generate a side-by-side HTML visual comparison sheet for reference vs rebuilt TTFs."""
import html
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
REPORTS = REPO / "reports"
REPORTS.mkdir(exist_ok=True)

STYLES = [
    ("BCSans-Light", "2023_03_14_BCSans-Light_2g.ttf"),
    ("BCSans-LightItalic", "2023_01_01_BCSans-LightItalic_2f.ttf"),
    ("BCSans-Regular", "2023_01_01_BCSans-Regular_2f.ttf"),
    ("BCSans-Italic", "2023_01_01_BCSans-Italic_2f.ttf"),
    ("BCSans-Bold", "2023_01_01_BCSans-Bold_2f.ttf"),
    ("BCSans-BoldItalic", "2023_01_01_BCSans-BoldItalic_2f.ttf"),
]

SAMPLES = [
    ("Latin & Kerning", "AVATAR To Way Yo fi fl 1234567890 — Province of British Columbia"),
    ("Extended Latin & Vietnamese", "Café résumé naïve Zürich Łódź Tiếng Việt: ă â đ ê ô ơ ư ế ề ể ễ ệ"),
    ("Greek & Cyrillic", "Ελληνικά αβγδεζ • Кириллица абвгдеёжз"),
    ("B.C. Indigenous Languages (FPCC 1)", "ʔayʔaǰuθəm • Anishinaabemowin • nēhiyawēwin • Dakelh • Dane-ẕaa Ẕáágéʔ • Dene Kʼe • diiʔdiitidq • Gitsenimx̱"),
    ("B.C. Indigenous Languages (FPCC 2)", "Haíɫzaqvḷa • Hulʼqʼumiʼnumʼ • Halqʼeméylem • hən̓q̓əmin̓əm̓ • Ktunaxa • Kwakʼwala • Lingít • Witsuwitʼen"),
    ("B.C. Indigenous Languages (FPCC 3)", "Nisg̱a’a • Nɬeʔkepmxcín • nsyilxcn • nuučaan̓uł • Nuxalk • Secwepemctsín • SENĆOŦEN • Sgüüx̲s"),
    ("B.C. Indigenous Languages (FPCC 4)", "Sḵwx̱wú7mesh sníchim • Sm’algya̱x • St̓át̓imcets • Tāłtān • Tsekʼene • Tsilhqot’in • Wuik̓ala • X̱aad Kil • X̄enaksialak̓ala"),
    ("Unified Canadian Aboriginal Syllabics", "ᐁ ᐃ ᐅ ᐊ ᐯ ᐱ ᐳ ᐸ ᑌ ᑎ ᑐ ᑕ ᑫ ᑭ ᑯ ᑲ ᓀ ᓂ ᓄ ᓇ ᔦ ᔨ ᔪ ᔭ ᗀ ᗁ ᗂ ᗃ"),
    ("Combining Marks & Diacritics", "a\u0301\u0323  e\u0302\u0328  o\u0304\u0301  k\u0331  x\u0331  q\u0313  t\u0313"),
]


def main():
    css = []
    for style, ref_file in STYLES:
        css.append(
            f"@font-face {{ font-family: 'Ref_{style}'; src: url('../reference/print/{ref_file}') format('truetype'); }}"
        )
        css.append(
            f"@font-face {{ font-family: 'Reb_{style}'; src: url('../fonts/{style}.ttf') format('truetype'); }}"
        )

    sections = []
    for style, _ in STYLES:
        rows = []
        for label, text in SAMPLES:
            esc = html.escape(text)
            rows.append(
                f"<tr><td><strong>{html.escape(label)}</strong></td>"
                f"<td style=\"font-family:'Ref_{style}',sans-serif;font-size:20px\">{esc}</td>"
                f"<td style=\"font-family:'Reb_{style}',sans-serif;font-size:20px\">{esc}</td></tr>"
            )
        sections.append(
            f"<h2>{style}</h2>"
            "<table><thead><tr><th>Category</th><th>Official Reference TTF</th><th>Rebuilt UFO -> TTF</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table>"
        )

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>BC Sans 2.0 Visual Regression Proof</title>
<style>
{chr(10).join(css)}
body {{ font-family: system-ui, sans-serif; margin: 24px; color: #111; }}
table {{ border-collapse: collapse; width: 100%; margin-bottom: 32px; }}
th, td {{ border: 1px solid #ddd; padding: 8px 10px; vertical-align: top; }}
th {{ background: #f5f5f5; text-align: left; }}
</style>
</head>
<body>
<h1>BC Sans 2.0 — Official Reference vs Rebuilt UFO Sources</h1>
<p>Open locally in any browser to inspect visual parity across all six styles.</p>
{''.join(sections)}
</body>
</html>
"""
    out = REPORTS / "visual_comparison.html"
    out.write_text(doc, encoding="utf-8")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()

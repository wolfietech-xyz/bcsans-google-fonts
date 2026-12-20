# BC Sans 2.1 — Google Fonts–compliant Sources

![BC Sans 2.1 Specimen](documentation/bcsans-specimen.png)

> **Reconstructed, editable UFO 3 sources for BC Sans 2.0, derived from the publicly distributed font binaries licensed under SIL OFL 1.1.**
>
> These files are **not** the original B.C. Government design sources (which were authored in FontLab `FL801` and have not been published publicly). They are faithfully reconstructed editable UFO 3 sources intended to preserve BC Sans 2.0's outlines, Indigenous-language support, OpenType layout features, and metrics with a reproducible `fontmake` build pipeline and automated regression test suite.

> [!IMPORTANT]
> **Looking to download and install BC Sans?**
> Do **not** download or hotlink font binaries from this repository for desktop or legacy enterprise use (the rebuilt `fonts/` binaries omit the legacy `DSIG` table and Mac Roman `cmap` subtable per modern OpenType / Google Fonts rules, which can affect OpenType feature activation in older software such as Microsoft Office 2010–2013).
>
> Instead, download the **official BC Sans 2.0 release** directly from the Province of British Columbia:
> - **[Official BC Sans Typeface Page (`gov.bc.ca`)](https://www2.gov.bc.ca/gov/content/governments/services-for-government/policies-procedures/bc-visual-identity/bc-sans)**
> - **Direct Downloads:** [Print ZIP (`bcsansfont_print.zip`)](https://www2.gov.bc.ca/assets/gov/british-columbians-our-governments/services-policies-for-government/policies-procedures-standards/web-content-development-guides/corporate-identity-assets/bcsansfont_print.zip) | [Web ZIP (`bcsansfont_web.zip`)](https://www2.gov.bc.ca/assets/gov/british-columbians-our-governments/services-policies-for-government/policies-procedures-standards/web-content-development-guides/corporate-identity-assets/bcsansfont_web.zip)
> - **Web Developers:** [`bcgov/bc-sans`](https://github.com/bcgov/bc-sans) / [`@bcgov/bc-sans` on npm](https://www.npmjs.com/package/@bcgov/bc-sans)

## Verified Fixes Inherited from `bcsans-2.0-fixes` (Included in BC Sans `2.101`)

In addition to Google Fonts compliance remediation (`USE_TYPO_METRICS`, expanded `usWinAscent`/`usWinDescent`, flattened transformed/nested composites, `smart_dropout`, GDEF/GPOS anchor fixes, and cleaned `name` records — audited in [`tests/intentional_diffs.json`](tests/intentional_diffs.json)), this `Version 2.101` build includes both upstream BC Sans 2.0 fixes from `bcsans-2.0-fixes`:

1. **6-Style Glyph Coverage Parity (`2f` / `2g` mismatch + `U+2212`):** Restores the 443 parent Noto Sans v2.000 Cyrillic codepoints and 16 weight-matched Nattilik UCAS Extended-A codepoints (`U+11AB0`–`U+11ABF`) present in official `BCSans-Light` (`2g`) across all 6 styles, plus `U+2212` (`MINUS SIGN`) and 4 Noto Sans Latin Extended-D counterparts (`3,524` identical codepoints in every style):

   ![BC Sans Style Parity Proof](documentation/style-parity-proof.png)

2. **6-Style `U+0315` (Combining Comma Above Right) Shaping Parity & Collision Fixes:**
   - **Kwak̕wala `ḵ̕w` / `Ḵ̕w` / `Ḵ̕W` (and decomposed `ḵ̕w` / `Ḵ̕W`):** Adds `Ḵ` (`U+1E34`) and `ḵ` (`U+1E35`) to the capital `[T K]` and lowercase `k̕w` contextual rules (matching `K`/`k` anchors & kerning), eliminating heavy ink collisions on `Ḵ̕w`/`Ḵ̕W` across 5 styles and the wide spacing fallback in Regular.
   - **Nuu-chah-nulth / Wakashan barred lambda `ƛ̕` (`U+019B` + `U+0315`):** Replaces the broken `(0, 0)` base anchor on `uni019B` across all 6 styles so `ƛ̕a` tucks cleanly into `ƛ`'s built-in 157-unit upper-right pocket (`0` collisions, fixing both the baseline drop in 5 styles and the excessive spacing gap in Regular).
   - **Sechelt / S'Klallam / non-digraph `U+0315` (`kw̕i`, `w̕t`, etc.):** Extends Regular's intentional spacing fallback (`uni02BC_1`, adding a matching bulbous `uni02BC_1` to `Light`) across all 6 styles so following letters (`a`, `i`, `l`, `t`) never collide (`0` collisions across 120/120 audited `U+0315` test checks).

   ![BC Sans U+0315 Shaping Proof](documentation/u0315-shaping-proof.png)

## Provenance & Reference Artifacts

All official BC Sans 2.0 binaries are preserved unchanged under `reference/` with verified SHA-256 checksums in [`reference/SHA256SUMS.txt`](reference/SHA256SUMS.txt):

- **Official B.C. Government distributions:**
  - Print ZIP: `https://www2.gov.bc.ca/assets/gov/british-columbians-our-governments/services-policies-for-government/policies-procedures-standards/web-content-development-guides/corporate-identity-assets/bcsansfont_print.zip`
  - Web ZIP: `https://www2.gov.bc.ca/assets/gov/british-columbians-our-governments/services-policies-for-government/policies-procedures-standards/web-content-development-guides/corporate-identity-assets/bcsansfont_web.zip`
  - Guide: `https://www2.gov.bc.ca/gov/content/governments/services-for-government/policies-procedures/bc-visual-identity/bc-sans`
- **Upstream web-font package:** `https://github.com/bcgov/bc-sans` (also published on npm as [`@bcgov/bc-sans`](https://www.npmjs.com/package/@bcgov/bc-sans))
- **Official glyph set chart:** [`reference/docs/bcsans-glyphset-2023.pdf`](reference/docs/bcsans-glyphset-2023.pdf) (`bcsans-glyphset-2023.pdf` from gov.bc.ca)
- **Unicode glyph test data:** [`reference/docs/bcsans_version2.csv`](reference/docs/bcsans_version2.csv) (from `bcgov/inclusive-names-service`; note: matches `BCSans-Light` — 443 of its 3,493 codepoints are absent from the other 5 styles, and it starts at `U+0028` so ASCII `U+0020`–`U+0027` are omitted)
- **Verified Noto Sans ancestry:** `notofonts/noto-source` commit `90ef993387c0254a34356fbb762ccecfbb5bc5bc` (`2017-09-15`, `Version 2.000;GOOG;noto-source:20170915:90ef993387c0`; see [`reports/noto_baseline.md`](reports/noto_baseline.md))

## Repository Layout

```text
bcsans-google-fonts/
├── AUTHORS.txt         # Official copyright holders (Google Fonts UFR)
├── BUILDING.md         # Toolchain setup, build pipelines, and script reference
├── CONTRIBUTORS.txt    # Project contributors (Google Fonts UFR)
├── CONTRIBUTING.md     # Provenance, versioning & regression-testing guidelines
├── OFL.txt             # Original SIL Open Font License v1.1
├── FONTLOG.txt         # Original BC Sans 2.0 FONTLOG
├── README.md           # Project overview, provenance, build & compatibility notes
├── documentation/      # Rendered specimen PNG, image-license.txt & LEGACY_COMPAT.md
├── sources/            # Reconstructed editable UFO 3 sources + Google Fonts build config
│   ├── BCSans-Light.ufo/
│   ├── BCSans-LightItalic.ufo/
│   ├── BCSans-Regular.ufo/
│   ├── BCSans-Italic.ufo/
│   ├── BCSans-Bold.ufo/
│   ├── BCSans-BoldItalic.ufo/
│   ├── config.yaml     # Google Fonts gftools-builder configuration
│   └── build.sh        # One-command POSIX reproducible build script
├── fonts/              # Rebuilt TrueType (.ttf) fonts compiled via fontmake
├── reference/          # Unchanged official BC Sans 2.0 print/web binaries, docs, SHA256SUMS.txt
├── scripts/            # Reproducible inventory, baseline, UFO/FEA reconstruction & QA scripts
├── tests/              # Automated font-table, hinting, and HarfBuzz shaping regression tests
│   └── corpora/        # Authoritative FPCC, FirstVoices, and BCGNIS Indigenous text corpora
├── reports/            # Phase 1 inventory, Phase 2 Noto baseline, Phase 7 QA reports
├── build.sh            # Root convenience wrapper for sources/build.sh
├── build.ps1           # Windows PowerShell reproducible build script
└── requirements.txt    # Pinned Python toolchain dependencies
```

## What Was Reconstructed vs. Unavailable

- **Reconstructed:**
  - Six independent static UFO 3 sources (`sources/BCSans-*.ufo/`) preserving original quadratic TrueType outlines (`qcurve`), contour directions, glyph order, Unicode `cmap`, advance widths (`hmtx`), `OS/2` / `hhea` / `head` / `post` metrics, and legacy TrueType hinting programs (`fpgm`, `prep`, `cvt `, `gasp`, and per-glyph instructions via UFO `public.truetype.*` lib keys).
  - Human-readable OpenType layout features (`features.fea`) recovered from `GSUB`, `GPOS` (`kern`, `mark`, `mkmk`), and `GDEF` (`GlyphClassDef`, `MarkAttachClassDef`).
- **Unavailable upstream:**
  - Original FontLab 8.0.1 (`.vfc`) editable masters, design notes, and any variable-font interpolation setup. (As recommended, the six static styles are kept as independent UFO 3 sources rather than fabricating variable-font masters.)

## Rebuilding & Verification

The reconstruction and verification pipeline uses `fontTools`, `ufoLib2`, `ufo-extractor`, `fontmake`, `uharfbuzz`, and `pytest` (exact pinned versions are recorded in [`requirements.txt`](requirements.txt); see [`BUILDING.md`](BUILDING.md) for the full build, QA, and script guide).

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 1. Re-run Phase 1 inventory & Phase 2 Noto baseline
python scripts/01_inventory.py
python scripts/02_noto_baseline.py

# 2. Reconstruct all six UFO 3 sources from reference binaries
python scripts/03_reconstruct_ufo.py

# 3. Compile reproducible TTF binaries with fontmake
./build.sh                  # Windows: .\build.ps1

# 4. Run automated table & HarfBuzz shaping regression suite
pytest tests/test_regression.py -v
```

## Known Differences from Official Binaries

Because `fontmake` / `ufo2ft` compiles from UFO 3 for modern OpenType and Google Fonts compliance rather than FontLab 8.0.1, there are **intentional legacy-compatibility differences** alongside benign binary-packing differences.

### Legacy Compatibility Differences (Important for Older Systems)

> [!WARNING]
> The rebuilt binaries in `fonts/` target **modern platforms and Google Fonts** (Windows 10/11, Office 2016+/365, macOS, Linux, browsers, HarfBuzz). They are **not** drop-in replacements for antiquated enterprise or pre-2016 desktop environments—use the [official Province of B.C. release (`gov.bc.ca`)](https://www2.gov.bc.ca/gov/content/governments/services-for-government/policies-procedures/bc-visual-identity/bc-sans) on legacy systems.

- **Missing `DSIG` table (affects Microsoft Office 2010–2013 & legacy Windows GDI apps):**
  - The official FontLab binaries include an 8-byte empty dummy `DSIG` table (`00 00 00 01 00 00 00 00`).
  - Older Microsoft Word / Office versions (2010–2013) and some legacy Windows font pickers checked for a `DSIG` table to identify TrueType-flavored OpenType fonts and **enable OpenType `GSUB`/`GPOS` features** (including contextual B.C. Indigenous diacritic positioning).
  - The rebuilt TTFs intentionally omit `DSIG` because current OpenType best practices and Google Fonts' `fontspector` QA checks fail on `DSIG`. *(Modern Office 2016+/365, Windows 10/11, browsers, and PDF engines ignore `DSIG`, and `.docx` files exported from Google Docs simply reference `"BC Sans"` by family name—meaning Office 2010 workstations with the official `gov.bc.ca` font installed remain unaffected.)*
- **Missing legacy Mac Roman `cmap` subtable (`platformID=1`, Format 6):**
  - The rebuilt TTFs preserve the full Unicode (`platformID=0`) and Windows Unicode (`platformID=3`) `cmap` subtables identically, but omit the obsolete 1980s single-byte Mac Roman subtable (212 glyphs; cannot represent Indigenous characters anyway). Only pre-OS X (Classic Mac OS 9) or 1990s Mac-only parsers ever read `platformID=1`.
- **Opt-in legacy build safeguard (`--legacy`):** First set up your build environment using [`BUILDING.md`](BUILDING.md). If you ever modify the UFO sources in the future and need to deploy custom builds onto Office 2010–2013 or antiquated systems, see [`documentation/LEGACY_COMPAT.md`](documentation/LEGACY_COMPAT.md) (`./build.sh --legacy` / `.\build.ps1 -Legacy`, outputting to gitignored `build/legacy/`).
- **Windows Font Viewer (`fontview.exe`) + Adobe PDF Printer garbled / `+3`-shifted text (affects both official `gov.bc.ca` and rebuilt TTFs):**
  - Printing directly from Windows Font Viewer to **Adobe PDF Printer** (whether the font is installed or not) produces overlapping Courier text shifted by `+3` in ASCII (e.g., `The quick` → `Wkh#txlfn`). This is **not** a font defect — it reproduces identically on the official `gov.bc.ca` BC Sans 2.0 binaries and is caused by Adobe PDF Printer's default `"Rely on system fonts only; do not use document fonts"` setting rejecting `fontview.exe`'s GDI font handoff and substituting Courier (`GID + 32`).
  - **Workaround:** Use **Microsoft Print to PDF**, or uncheck `"Rely on system fonts only; do not use document fonts"` under **Adobe PDF → Printing Preferences → Adobe PDF Settings**.

### Benign Compiler Differences & Verified Exact Parity

- **11 of 17 OpenType tables are byte-for-byte identical** across the compiled TTFs (`OS/2`, `hhea`, `hmtx`, `maxp`, `name`, `post`, `GDEF`, `fpgm`, `prep`, `cvt `, `gasp`).
- **Binary packing & timestamps:** Binary table ordering, checksums, `head.modified` timestamps, and compiled `glyf` / `GSUB` / `GPOS` subtable packing differ (`fontTools` packs `glyf`, `GSUB`, and `GPOS` ~35% more compactly with zero functional or shaping differences).
- **Verified exact parity across all 6 styles (`tests/test_regression.py`):**
  - **Outlines, geometry & Apple CoreText composite flags:** Zero point coordinate, contour-endpoint, on/off-curve flag, composite `(x, y)` offset, transform matrix, or `0x1000` (`UNSCALED_COMPONENT_OFFSET`) flag differences across all glyphs (enforced by `scripts/06_fix_composite_flags.py`).
  - **TrueType hinting:** `fpgm`, `prep`, `cvt `, `gasp`, and every per-glyph hinting instruction bytecode are preserved byte-for-byte (`0` differences across all 6 styles).
  - **Tables & shaping:** Unicode `cmap`, `name` records, `OS/2` (`fsSelection` and metrics), `hhea`/`head`/`hmtx` advance widths and vertical metrics, OpenType `GSUB`/`GPOS` feature sets, and HarfBuzz shaping across Latin, extended Latin, Greek, Cyrillic, Vietnamese, Unified Canadian Aboriginal Syllabics, combining marks, all 36 B.C. First Nations language names, and the authoritative FPCC / FirstVoices / BCGNIS Indigenous corpora in [`tests/corpora/`](tests/corpora/README.md) are verified identical.

## Licensing & Google Fonts Submission Notes

- Licensed under the **SIL Open Font License, Version 1.1** ([`OFL.txt`](OFL.txt)):
  - `Copyright (c) 2015, Google Inc.`
  - `Copyright (c) 2023, Province of B.C. 2023`
- Per Google Fonts onboarding guidelines, any upstream submission to `google/fonts` requires resolving copyright-holder CLA participation (Province of British Columbia), naming/derivative curation review, and separating any Google Fonts compliance fixes (`reports/fontspector_rebuilt.md`) from the faithful reconstruction baseline.

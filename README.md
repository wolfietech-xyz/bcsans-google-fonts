# BC Sans 2.0 — Reconstructed Editable Sources

> **Reconstructed, editable UFO 3 sources for BC Sans 2.0, derived from the publicly distributed font binaries licensed under SIL OFL 1.1.**
>
> These files are **not** the original B.C. Government design sources (which were authored in FontLab `FL801` and have not been published publicly). They are faithfully reconstructed editable UFO 3 sources intended to preserve BC Sans 2.0's outlines, Indigenous-language support, OpenType layout features, and metrics with a reproducible `fontmake` build pipeline and automated regression test suite.

## Provenance & Reference Artifacts

All official BC Sans 2.0 binaries are preserved unchanged under `reference/` with verified SHA-256 checksums in [`reference/SHA256SUMS.txt`](reference/SHA256SUMS.txt):

- **Official B.C. Government distributions:**
  - Print ZIP: `https://www2.gov.bc.ca/assets/gov/british-columbians-our-governments/services-policies-for-government/policies-procedures-standards/web-content-development-guides/corporate-identity-assets/bcsansfont_print.zip`
  - Web ZIP: `https://www2.gov.bc.ca/assets/gov/british-columbians-our-governments/services-policies-for-government/policies-procedures-standards/web-content-development-guides/corporate-identity-assets/bcsansfont_web.zip`
  - Guide: `https://www2.gov.bc.ca/gov/content/governments/services-for-government/policies-procedures/bc-visual-identity/bc-sans`
- **Upstream web-font package:** `https://github.com/bcgov/bc-sans`
- **Unicode glyph test data:** [`reference/docs/bcsans_version2.csv`](reference/docs/bcsans_version2.csv) (from `bcgov/inclusive-names-service`)
- **Verified Noto Sans ancestry:** `notofonts/noto-source` commit `90ef993387c0254a34356fbb762ccecfbb5bc5bc` (`2017-09-15`, `Version 2.000;GOOG;noto-source:20170915:90ef993387c0`; see [`reports/noto_baseline.md`](reports/noto_baseline.md))

## Repository Layout

```text
bc-sans-source/
├── reference/          # Unchanged official BC Sans 2.0 print/web binaries, docs, SHA256SUMS.txt
├── sources/            # Reconstructed editable UFO 3 sources (6 static styles)
│   ├── BCSans-Light.ufo/
│   ├── BCSans-LightItalic.ufo/
│   ├── BCSans-Regular.ufo/
│   ├── BCSans-Italic.ufo/
│   ├── BCSans-Bold.ufo/
│   └── BCSans-BoldItalic.ufo/
├── fonts/              # Rebuilt TrueType (.ttf) fonts compiled via fontmake
├── scripts/            # Reproducible inventory, baseline, UFO/FEA reconstruction scripts
├── tests/              # Automated font-table and HarfBuzz shaping regression tests
├── reports/            # Phase 1 inventory, Phase 2 Noto baseline, Phase 7 QA reports
├── build.sh            # POSIX reproducible build script
├── build.ps1           # Windows PowerShell reproducible build script
├── requirements.txt    # Pinned Python toolchain dependencies
├── OFL.txt             # Original SIL Open Font License v1.1
└── FONTLOG.txt         # Original BC Sans 2.0 FONTLOG
```

## What Was Reconstructed vs. Unavailable

- **Reconstructed:**
  - Six independent static UFO 3 sources (`sources/BCSans-*.ufo/`) preserving original quadratic TrueType outlines (`qcurve`), contour directions, glyph order, Unicode `cmap`, advance widths (`hmtx`), and `OS/2` / `hhea` / `head` / `post` metrics.
  - Human-readable OpenType layout features (`features.fea`) recovered from `GSUB`, `GPOS` (`kern`, `mark`, `mkmk`), and `GDEF` (`GlyphClassDef`, `MarkAttachClassDef`).
- **Unavailable upstream:**
  - Original FontLab 8.0.1 (`.vfc`) editable masters, design notes, and any variable-font interpolation setup. (As recommended, the six static styles are kept as independent UFO 3 sources rather than fabricating variable-font masters.)

## Rebuilding & Verification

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

Because `fontmake` / `ufo2ft` compiles from UFO 3 rather than FontLab 8.0.1:
- Binary table layout, checksums, and `name` table serialization differ from the FontLab binaries.
- Legacy TrueType hinting instructions (`cvt `, `fpgm`, `prep`) and empty `DSIG` tables are not carried through raw UFO 3 compilation (autohinting can be applied separately if needed).
- Unicode coverage, advance widths, vertical metrics, glyph bounding boxes, OpenType feature sets, and HarfBuzz shaping across Latin, extended Latin, Greek, Cyrillic, Vietnamese, Unified Canadian Aboriginal Syllabics, combining marks, and all 36 B.C. First Nations language names are verified equivalent by `tests/test_regression.py`.

## Licensing & Google Fonts Submission Notes

- Licensed under the **SIL Open Font License, Version 1.1** ([`OFL.txt`](OFL.txt)):
  - `Copyright (c) 2015, Google Inc.`
  - `Copyright (c) 2023, Province of B.C. 2023`
- Per Google Fonts onboarding guidelines, any upstream submission to `google/fonts` requires resolving copyright-holder CLA participation (Province of British Columbia), naming/derivative curation review, and separating any Google Fonts compliance fixes (`reports/fontspector_rebuilt.md`) from the faithful reconstruction baseline.

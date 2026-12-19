# Building BC Sans 2.0 from Source

This guide covers setting up the Python toolchain, compiling the six static BC Sans 2.0 `.ttf` binaries from the editable UFO 3 sources in `sources/`, running the automated regression suite, and building optional Google Fonts or legacy-compatible outputs.

---

## 1. Prerequisites & Environment Setup

- **Python:** 3.11 or newer
- **Core Python dependencies** (pinned in [`requirements.txt`](requirements.txt)):
  `fonttools[woff,ufo]`, `ufoLib2`, `ufo-extractor`, `defcon`, `fontmake`, `uharfbuzz`, `pytest`
- **Optional tools:**
  - [`gftools`](https://github.com/googlefonts/gftools) + `ttfautohint` (to test Google Fonts' `gftools builder sources/config.yaml` pipeline)
  - [`fontspector`](https://github.com/fonttools/fontspector) (to regenerate [`reports/fontspector_rebuilt.md`](reports/fontspector_rebuilt.md))
  - [`resvg`](https://github.com/linebender/resvg) (to regenerate [`documentation/bcsans-specimen.png`](documentation/bcsans-specimen.png))

### macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Windows (PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

---

## 2. Standard Build (Faithful Modern TTFs → `fonts/`)

Builds all six static styles (`Light`, `LightItalic`, `Regular`, `Italic`, `Bold`, `BoldItalic`) from `sources/BCSans-*.ufo/` using `fontmake --keep-overlaps --keep-direction`, then runs `scripts/06_fix_composite_flags.py` to preserve `UNSCALED_COMPONENT_OFFSET` (`0x1000`) for Apple CoreText parity.

### macOS / Linux
```bash
./sources/build.sh
# or via the root wrapper:
./build.sh
```

### Windows (PowerShell)
```powershell
.\build.ps1
```

Compiled binaries are written to:
```text
fonts/
├── BCSans-Light.ttf
├── BCSans-LightItalic.ttf
├── BCSans-Regular.ttf
├── BCSans-Italic.ttf
├── BCSans-Bold.ttf
└── BCSans-BoldItalic.ttf
```

---

## 3. Verification & Automated Regression Suite

Verify the archived official reference binaries against [`reference/SHA256SUMS.txt`](reference/SHA256SUMS.txt):
```bash
# macOS / Linux (or Git Bash on Windows)
sha256sum -c reference/SHA256SUMS.txt
```

Run the full 168-test table, outline, TrueType hinting, and HarfBuzz shaping regression suite (covering all six authoritative B.C. Indigenous corpora in [`tests/corpora/`](tests/corpora/README.md)):
```bash
pytest tests/test_regression.py -v
```

---

## 4. Google Fonts Builder Pipeline (`sources/config.yaml`)

To test compilation with Google Fonts' official `gftools-builder` pipeline (which decomposes transformed composites and runs `ttfautohint` per [`sources/config.yaml`](sources/config.yaml)):

```bash
pip install gftools
gftools builder sources/config.yaml
```

To run Google Fonts QA checks against the compiled fonts:
```bash
fontspector --profile googlefonts fonts/BCSans-*.ttf --ghmarkdown reports/fontspector_rebuilt.md
```

---

## 5. Opt-In Legacy Compatibility Build (`--legacy` → `build/legacy/`)

For building modified UFOs with the legacy 8-byte empty `DSIG` table and Mac Roman `cmap` subtable (`platformID=1`, Format 6) required by older software such as Microsoft Office 2010–2013:

```bash
# macOS / Linux
./build.sh --legacy
```

```powershell
# Windows PowerShell
.\build.ps1 -Legacy
```

Or post-process already-compiled `fonts/` directly:
```bash
python scripts/08_build_legacy.py --input-dir fonts --output-dir build/legacy
```

Outputs are written to gitignored `build/legacy/`. See [`documentation/LEGACY_COMPAT.md`](documentation/LEGACY_COMPAT.md) for full details.

---

## 6. Re-Running Full Reconstruction & Reports

All reconstruction and reporting scripts live under `scripts/` and can be re-run end-to-end from the archived reference binaries in `reference/print/`:

| Step | Script | Output |
| --- | --- | --- |
| Phase 1 binary inventory | `python scripts/01_inventory.py` | `reports/inventory.{json,md}` |
| Phase 2 Noto Sans baseline diff | `python scripts/02_noto_baseline.py` | `reports/noto_baseline.{json,md}` *(fetches Noto Sans v2.000 if uncached)* |
| Phase 3–4 UFO 3 + FEA reconstruction | `python scripts/03_reconstruct_ufo.py` | `sources/BCSans-*.ufo/` |
| Phase 5 composite flag parity | `python scripts/06_fix_composite_flags.py` | Updates `0x1000` on `fonts/BCSans-*.ttf` |
| Phase 6 visual proof sheet | `python scripts/05_visual_proof.py` | `reports/visual_comparison.html` |
| Specimen image render | `python scripts/07_render_specimen.py` | `documentation/bcsans-specimen.png` *(requires `resvg`)* |
| Opt-in legacy build | `python scripts/08_build_legacy.py` | `build/legacy/BCSans-*.ttf` |

---

## 7. Troubleshooting

- **Windows PowerShell script execution policy:** If `.\build.ps1` is blocked by execution policy, run:
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\build.ps1
  ```
- **Deterministic builds & timestamps:** `fontmake` writes the current timestamp into `head.modified`. To fix `head.modified` across rebuilds, set `SOURCE_DATE_EPOCH` in your shell before running `build.sh` / `build.ps1`.
- **Editing guidelines:** Before modifying glyphs or tables for a compliance branch or fork, review [`CONTRIBUTING.md`](CONTRIBUTING.md).

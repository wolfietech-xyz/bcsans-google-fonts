# Legacy System Compatibility Build (`--legacy`)

> [!IMPORTANT]
> **If you only need unmodified BC Sans 2.0 on Windows Office 2010–2013 or legacy systems:**
> Do **not** build from source—install the official Province of British Columbia release directly from [gov.bc.ca](https://www2.gov.bc.ca/gov/content/governments/services-for-government/policies-procedures/bc-visual-identity/bc-sans) (also archived unchanged under [`../reference/print/`](../reference/print/)).

## Why This Opt-In Flag Exists (Anti-Bit-Rot Safeguard)

The default build (`fonts/BCSans-*.ttf`) intentionally follows modern OpenType and Google Fonts requirements: it omits the legacy empty `DSIG` table and the obsolete 1980s Mac Roman `cmap` subtable (`platformID=1`).

However, if the editable UFO 3 sources in `sources/` are ever modified in the future (for example, to fix a glyph, add a new B.C. Indigenous character, or maintain a BC Sans 2.1/3.0 derivative) and those **modified** fonts must still be deployed onto older government or enterprise workstations, the `--legacy` build mode lets you regenerate full legacy compatibility from the exact same `sources/` without maintaining a separate Git branch.

## What `--legacy` Adds

Running the legacy build writes post-processed TTFs into `build/legacy/` (gitignored so `fonts/` stays strictly Google Fonts-compliant):

1. **Standard 8-byte empty `DSIG` table (`0000000100000001` — `ulVersion=1, usFlag=1, usNumSigs=0`):**
   - Older Microsoft Office versions (**Word / Office 2010–2013**) and legacy Windows GDI font pickers check for a `DSIG` table to identify TrueType-flavored OpenType fonts and enable `GSUB`/`GPOS` OpenType layout features (including contextual B.C. Indigenous diacritic positioning).
2. **Mac Roman `cmap` subtable (`platformID=1, platEncID=0, format=6`, 212 entries):**
   - Matches the official FontLab binaries byte-for-byte for legacy pre-OS X / Mac Roman parsers (while keeping full Unicode `platformID=0` and Windows Unicode `platformID=3` subtables untouched).
3. **Composite `0x1000` (`UNSCALED_COMPONENT_OFFSET`) flags:**
   - Already preserved on `fonts/`, and re-verified on `build/legacy/` for Apple CoreText parity.

## Usage

### Full rebuild from UFO sources + legacy output
```bash
# macOS / Linux
./build.sh --legacy
# or directly:
./sources/build.sh --legacy
```

```powershell
# Windows PowerShell
.\build.ps1 -Legacy
```

### Generate `build/legacy/` directly from existing `fonts/`
```bash
python scripts/08_build_legacy.py --input-dir fonts --output-dir build/legacy
```

Output files are written to:
```text
build/legacy/
├── BCSans-Light.ttf
├── BCSans-LightItalic.ttf
├── BCSans-Regular.ttf
├── BCSans-Italic.ttf
├── BCSans-Bold.ttf
└── BCSans-BoldItalic.ttf
```

## Verification

`tests/test_regression.py` automatically tests `scripts/08_build_legacy.py` across all six styles to verify that the generated legacy `DSIG` bytes and Mac Roman `cmap` subtable match the official `reference/print/*.ttf` binaries identically.

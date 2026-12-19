# Contributing & Maintenance Guidelines

Thank you for helping maintain the reconstructed editable UFO 3 sources for **BC Sans 2.0** (`bcsans-google-fonts`) and preparing the typeface for Google Fonts / Google Docs onboarding.

---

## 1. Provenance, Licensing & Versioning (This Repo and Forks)

- **License & Copyrights:** BC Sans is licensed under the **SIL Open Font License, Version 1.1** ([`OFL.txt`](OFL.txt)) with **no Reserved Font Name (RFN)**. Any derivative or fork must keep `OFL.txt` and the existing copyright notices (`Google Inc.` and `Province of B.C.`) intact.
- **Do not misrepresent modified builds:** Never present reconstructed UFOs or modified builds as the original Province of British Columbia FontLab sources or official `gov.bc.ca` downloads.
- **Keep `reference/` frozen:** `reference/print/`, `reference/web/`, `reference/docs/`, and `reference/SHA256SUMS.txt` serve as the immutable official BC Sans 2.0 provincial baseline. Only update `reference/` if the Province of British Columbia publishes a new official upstream release (e.g., BC Sans 3.0), in a dedicated baseline commit.
- **Separate faithful reconstruction from compliance/design edits:**
  - Keep `main` as the faithful BC Sans 2.0 reconstruction baseline.
  - Place Google Fonts QA fixes (see [`reports/fontspector_rebuilt.md`](reports/fontspector_rebuilt.md)) or future glyph fixes on a dedicated branch (e.g., `google-fonts-compliance`) or fork.
- **Versioning modified builds:** Whenever a branch or fork intentionally modifies glyphs, metrics, or OpenType tables beyond BC Sans 2.0:
  1. Bump `versionMajor` / `versionMinor` in each modified `sources/BCSans-*.ufo/fontinfo.plist` (e.g., `2.000` -> `2.001` or `2.100`).
  2. Update `nameID 5` with a clear build/fork provenance tag (e.g., `Version 2.001;bcsans-google-fonts`).
  3. Record what changed from the official BC Sans 2.0 baseline—and why—in `FONTLOG.txt` and/or `CHANGELOG.md`.

---

## 2. Regression Testing & Protecting the B.C. Provincial Standard

Before opening a pull request or shipping a fork, run the automated build and regression suite:

```bash
./sources/build.sh          # Windows: .\build.ps1
pytest tests/test_regression.py -v
```

*(If deploying a modified build to antiquated systems such as Microsoft Office 2010–2013, also see [`documentation/LEGACY_COMPAT.md`](documentation/LEGACY_COMPAT.md).)*

### 2.1 Hard Provincial-Standard Invariants (Required)

Even when glyphs or tables are intentionally improved on a compliance branch or fork, the following invariants **must never regress**:

1. **Monotonic Unicode coverage (`ref_cmap <= reb_cmap`):** You may *add* missing codepoints (for example, reconciling the 443 codepoints currently unique to `BCSans-Light`), but never silently drop any character supported by official BC Sans 2.0.
2. **Intact B.C. Indigenous language shaping (zero `.notdef` / tofu):** Every grapheme, NFC/NFD sequence, keyboard output, place name, community name, and Cree syllabic phrase in [`tests/corpora/`](tests/corpora/README.md) must continue to shape cleanly under HarfBuzz with valid clusters and mark positioning.
3. **Stable vertical metrics & family architecture:** `unitsPerEm` (`1000`), `hhea` / `OS/2` vertical metrics, and weight classes (`300`, `400`, `700`) must remain consistent across all six styles unless explicitly documented and justified.
4. **Apple CoreText & Windows hinting safety:** Keep `UNSCALED_COMPONENT_OFFSET` (`0x1000`) on transformed composites (on faithful builds) or cleanly decompose transformed composites + re-autohint via `gftools-builder` / `ttfautohint` (on Google Fonts compliance builds).

### 2.2 Explicit Intentional-Diff Allowlist (`tests/intentional_diffs.json`) — *Not Yet Implemented*

> [!NOTE]
> **Status: Planned / Not yet implemented.**

Currently, [`tests/test_regression.py`](tests/test_regression.py) runs in **strict 1:1 parity mode** against `reference/print/*.ttf` (every glyph outline, composite flag, hinting bytecode, metric, `name` record, and HarfBuzz output must match official BC Sans 2.0 with zero diffs).

Before landing intentional glyph, outline, or metadata changes on a compliance branch or fork, the test suite should be extended with a reviewed manifest (`tests/intentional_diffs.json`) so that:
- **Unlisted glyphs and tables** remain strictly verified 1:1 against the frozen BC Sans 2.0 provincial baseline (preventing accidental collateral damage).
- **Intentionally modified glyphs, added codepoints, or updated `name` IDs** are explicitly declared with a human-readable rationale, providing a machine-verified audit trail for both Google Fonts reviewers and B.C. Government maintainers.

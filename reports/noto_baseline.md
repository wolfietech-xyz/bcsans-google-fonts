# Phase 2: Noto Sans Ancestry & Baseline Comparison

- **Upstream `noto-source` commit (from BC Sans `nameID 5`):** `90ef993387c0254a34356fbb762ccecfbb5bc5bc` (2017-09-15T14:31:39Z)
- **Commit message:** `Merge branch 'master' of https://github.com/googlei18n/noto-source`
- **URL:** https://github.com/notofonts/noto-source/commit/90ef993387c0254a34356fbb762ccecfbb5bc5bc
- **Matched Noto Sans baseline binary:** `https://raw.githubusercontent.com/notofonts/noto-fonts/v2017-09-19-phase3-second/hinted/NotoSans-Regular.ttf`
- **Baseline `nameID 5`:** `Version 2.000;GOOG;noto-source:20170915:90ef993387c0; ttfautohint (v1.7)`

## Codepoint & Outline Comparison (`BCSans-Regular` vs `NotoSans-Regular`)

- Glyphs: BC Sans **3578** vs Noto Sans **3246**
- Mapped codepoints: BC Sans **3060** vs Noto Sans **2793**
- Shared codepoints: **2350** (identical outlines: **204**, modified outlines: **2146**, modified widths: **1**)
- Newly added codepoints in BC Sans: **710** | Removed from Noto Sans: **443**

### Added Codepoints by Unicode Block

| Unicode Block | Count |
|---|---:|
| Unified Canadian Aboriginal Syllabics | 640 |
| Unified Canadian Aboriginal Syllabics Extended | 70 |

### Vertical Metrics

- BC Sans: `{'hhea_ascent': 1069, 'hhea_descent': -293, 'typo_ascender': 1069, 'typo_descender': -293, 'win_ascent': 1069, 'win_descent': 293}`
- Noto Sans: `{'hhea_ascent': 1069, 'hhea_descent': -293, 'typo_ascender': 1069, 'typo_descender': -293, 'win_ascent': 1069, 'win_descent': 293}`

### OpenType Features

- GSUB BC Sans: `['aalt', 'c2sc', 'case', 'ccmp', 'dnom', 'frac', 'lnum', 'locl', 'numr', 'onum', 'ordn', 'pnum', 'rtlm', 'smcp', 'subs', 'sups', 'tnum', 'zero']`
- GSUB Noto Sans: `['aalt', 'c2sc', 'case', 'ccmp', 'dnom', 'frac', 'lnum', 'locl', 'numr', 'onum', 'ordn', 'pnum', 'rtlm', 'smcp', 'subs', 'sups', 'tnum', 'zero']`
- GPOS BC Sans: `['kern', 'mark', 'mkmk']`
- GPOS Noto Sans: `['kern', 'mark', 'mkmk']`

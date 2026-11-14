# 2026-11-12 — the double-claim pages (7-8) re-rendered with discriminative type hues

## Question

The user (2026-11-11): `5th-LNv` (#ffbb78) and `LNd_CRY+_ITP+` (#ff7f0e) "are nearly the same" on
the validation-expansion deck. `04.TYPE_HUE_OVERRIDE` moves `5th-LNv` to `219`'s purple #9467bd
(CIE76 dE 111.8 from the orange; L* 51, dark enough for `50`'s `dev > 90` ink classifier);
`LNd_CRY+_ITP+` keeps its orange. `52` applies it to the crop-scheme pages (11/14); this script
rebuilds `45`'s two double-claim pages (7-8), which `45` can only append.

## What this run did

- Re-rendered the two double scenes through `45.scene_for` (neuron alpha 0.8, overridden hues):
  `double-claim-by-letter` (2 layers) and `double-claim-per-neuron` (4 layers).
- Rebuilt the two pages with `22`'s builders exactly as `45` does, then replaced them in place:
  append new two, drop old two by title (`05.drop_pages`), move new two back to indices 6-7.
- Because two pages leave and two arrive at the same indices, every other page kept its position
  and its embedded pictures byte-identical; only previews 7-8 were redrawn (`28.preview_slide`).

## Result / gates (measured)

- Pages 7-8 replaced, 6 pictures (2 aggregate panels + 4 portraits); 20 pages total.
- Every other page's ordered picture digests unchanged; `05.check_geometry` clean; previews outside
  7-8 byte-identical (the builders' scratch previews 21-22 pruned).
- Final deck sha `3036bce5c0aa857c…`. Pre-run deck + previews archived at
  `archive/2026-11-12_banc03-deck-before-double-hue/figures/` (by the preceding `52` step).
- DROCAT `c8374433` dirty (unrelated vispath work; the skeleton backend is committed).

## Reproduction

```bash
python analysis/247_double_claim_hue_pages.py --stamp 20261111_doublehue
```

Run order for a full deck refresh: `52` (crop schemes) -> `246` (relocate excluded page) -> `247`
(double-claim pages). See `records/2026-11-12_type_mapper-crop-scheme-gallery-probe-run/record.md`.

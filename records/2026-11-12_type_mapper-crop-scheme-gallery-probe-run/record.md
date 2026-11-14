# 2026-11-12 — crop-scheme gallery rebuilt with the double-claim type-hue override (banc03 deck)

## Question

Follow-on to the 2026-11-11 CB2989 ink override: the user also found `5th-LNv` (#ffbb78) and
`LNd_CRY+_ITP+` (#ff7f0e) "nearly the same" on the MCNS crop-scheme pages. `04.TYPE_HUE_OVERRIDE`
(deck-scoped, applied by `45`/`52` after `load_palette`, NOT by the plate) moves `5th-LNv` to
`219`'s purple #9467bd; `LNd_CRY+_ITP+` keeps orange. This run rebuilds `52`'s nine pages (11-20).

## What changed in 52

- `hue_of` consults `M04.TYPE_HUE_OVERRIDE`; `carries_override(r)` = bodyId in `NEURON_HUE_OVERRIDE`
  OR settled in `TYPE_HUE_OVERRIDE`, used by `--reuse-stamp` to refresh exactly the scenes carrying
  an overridden hue.
- The override gate now compares only DIFFERENT inks (same-type neurons legitimately share a hue),
  and refuses dead overrides for both ids and types.

## Runs (this folder holds the scratch passes as sidecars + the deliverable manifest)

- Mixed render from stamp `20261110_ink8e24aa`: reused 13 scene sets; re-rendered the MCNS portraits
  (36 neurons), BANC portraits (24, carries the CB2989 override), and the aggregates
  `_L pair`, `12254 · 5th-LNv`, `BANC · retyped → s-CPDN3A (1)`. The `11901 · LNd` aggregate keeps
  orange and was reused.
- Deliverable compose against `figures/type_mapper-validation-expansion_banc03.pptx` via
  `--out-deck` (52 keys that wording "PROBE"; it is the banc03 deliverable). 20 pages, 9 replaced,
  304 pictures, geometry clean; pages 1-10 and 13 foreign and byte-identical.
- The rebuild relocated the foreign excluded page to 11; `246` moved it back to 13, and `247`
  replaced the double-claim pages 7-8. Final deck sha `3036bce5c0aa857c…`.

## Gates (measured)

60 rows / 16 groups; worst midline drift 2 px (floor 6); 46 crops clamped — same as prior runs.
Pre-run deck + previews archived at `archive/2026-11-12_banc03-deck-before-double-hue/figures/`.

## Reproduction

```bash
python analysis/52_crop_scheme_gallery.py --stamp 20261111_doublehue --skip-render \
  --consensus-src BANC=data/raw/skeleton_profiles/type_mapper-full5-banc03/BANC \
  --out-deck figures/type_mapper-validation-expansion_banc03.pptx
python analysis/246_excluded_nonclock_crop_page.py --stamp 20261110_215200
python analysis/247_double_claim_hue_pages.py --stamp 20261111_doublehue
```

# 2026-10-29 — validation-expansion deck: BANC 197 and the 11th fragment

## Question

Carry the BANC 198→197 cut and the newly excluded fragment-only CB3767
`720575941487532610` into `figures/type_mapper-validation-expansion_banc03.pptx` — the
validation deck counterpart of the 23rd entry added to
`data/clock_validated_expanded/BANC_validated_unmatched22_network-20261009_111337.html` on
2026-10-29. The deck's BANC crop-scheme group reads the network's filed edge list, so the
new fragment is the eleventh member of `BANC · DN3 fragments (borrowed)`.

## Inputs

- `data/clock_validated_expanded/BANC_validated_197.csv` — the active BANC population (197):
  the six `retyped_clock`, one `verified_added` (SMP540) and six `SMP217` rows.
- `data/clock_validated_expanded/BANC_validated_198.csv` — provenance for the one removed
  fragment's native name and settled letter (`CB3767`, `s-CPDN3C`); it is not an active member.
- `data/clock_validated_expanded/BANC_validated_unmatched22_edgelist.csv` — 65 rows / 23
  neurons, now 11 fragment sources.
- `data/clock_validated_expanded/MCNS_validated_245.csv`, the 16-group enumeration, and
  `records/2026-10-09_type_mapper-cropping-midline-test/midline_measurement.json`.
- BANC mesh-subtraction consensus: `data/raw/skeleton_profiles/type_mapper-full5-banc03/BANC`
  (same 0.03 mesh alpha as this run's scenes); MCNS from the default same-alpha source.

## Outputs

- `figures/type_mapper-validation-expansion_banc03.pptx` — 19 pages / **388** pictures,
  sha256 `a7367d5b3509cda2a7ee474b3af8f4b34c36746dda303c5dd279861f0b296acd`,
  43,381,985 B. Pages 11–19 replaced; pages 1–10 carried over with their embedded-picture
  digests unchanged (3/22/14/3/26/2/2/4/2/6).
- `figures/type_mapper-validation-expansion_banc03/{1..19}.png` — previews; 11–16 and 18
  rewritten, 1–10, 17 and 19 byte-identical to the pre-run copies.
- `data/processed/type_mapper-crop-scheme-gallery-20261029_010500/` — 60 portraits, 16 group
  aggregates, 240 row crops + 64 group crops, `gallery_rows.csv`, `render_index.json` (ignored).
- `records/2026-10-29_type_mapper-validation-expansion-banc03-197/{run_manifest.json,
  provenance.json, record.md}`.

## Result

- Population **60 rows / 16 groups / 9 groups of more than one neuron**; 240 per-neuron +
  64 group crops.
- Page 12, `BANC groups`: `BANC · DN3 fragments (borrowed) — 11 neurons`; page 18,
  `per-neuron rows, page 6/7: 12 neurons in 2 bands` (the 11 fragments + SMP540).
- New row `720575941487532610`: native `CB3767`, settled `s-CPDN3C (excluded)`,
  `block-dorsal [borrowed]`, status `removed (validated fragment exclusion)`, rendered red as
  a fragment. Its caption differs from the ten curated fragments' `settled blank` and from the
  active rows, which carry no `(excluded)` suffix.
- The same group's aggregate has 11 red layers; `gallery_rows.csv` carries the new row's
  settled letter, borrowed block and four crop boxes.

## Gates

- The 11 fragment sources are exactly the filed edge list's `source` set; none is in
  `BANC_validated_197.csv`; exactly one is in the 198 provenance table (the validated
  exclusion); its settled letter resolves to one block (`block-dorsal`).
- The 60-row census, 16-group census and 59→60 update are printed from measurement.
- Every image is certified against its scene's `render_params.json`: `neuron_alpha 0.8`,
  column, dataset and layer count.
- Group alignment: the fragments' aggregate mesh box equals its members' shared box
  (11 members, 2834 core px vs 3573 summed); all 16 aggregates distinct per column.
- Containment: 60/60 rows and 16/16 aggregates pass after clamping; 46 crops clamp on at
  least one edge (the known portrait top-edge clamp), worst midline drift **2 px** (floor 6).
- The append is additive by measurement: pages 1–10's embedded-picture digest lists are
  identical before and after; previews 1–10, 17 and 19 are byte-identical; 304 pictures on
  the nine replaced pages; `05.check_geometry` clean; no stale previews pruned.
- All pictures on pages 11–19 are newly rendered at BANC mesh alpha 0.03.

## Caveats

- The first compose used the default BANC consensus (`type_mapper-validated2`, 0.02 mesh) and
  gate 5 refused: the 0.03 mesh survived subtraction and every arbor box read as the mesh
  extent (first refusal on `720575941450021813`, arbor [30,30,1874,598] against population
  [274,5,1408,490]). The rerun used `--consensus-src
  BANC=data/raw/skeleton_profiles/type_mapper-full5-banc03/BANC` with `--skip-render`; no
  pixels were re-rendered between the failed compose and the pass.
- The MCNS pages 11 and 13–16 were replaced with fresh renders of unchanged MCNS populations;
  page 11/14–16 picture bytes differ, page 13/17/19 are identical. Content, groups and counts
  are unchanged.
- Pages 1–3 remain `22`'s curator-22 review: **10 curated fragments**, 6 retyped and 6
  excluded. The eleventh fragment exists only in the validated-table cut and therefore
  appears in the crop-scheme pages (12/18), not in the curator's 22 portrait grids.
- The new fragment's `arbor_box` is null after mesh subtraction (a fragment core only); its
  `core_box` is contained in the page-18 `population` and `block` crops. This is expected for
  a fragment and is why the row keeps the borrowed `block-dorsal` frame.
- The pre-run deck and previews are archived at
  `archive/2026-10-29_banc03-deck-197/figures/type_mapper-validation-expansion_banc03.pptx`
  and `…/type_mapper-validation-expansion_banc03/` (all 19 previews, including the unchanged
  ones, so the previous generation is complete).
- DROCAT `323572b` clean for the render and compose (provenance.json); the deck's pages 1–10
  keep their earlier 2026-10-11 grades and are untouched.

## Reproduction

```bash
python analysis/52_crop_scheme_gallery.py --stamp 20261029_010500 \
  --consensus-src BANC=data/raw/skeleton_profiles/type_mapper-full5-banc03/BANC \
  --out-deck figures/type_mapper-validation-expansion_banc03.pptx
```

The first pass omitted `--consensus-src` and failed gate 5; `--skip-render` reuses the same
stamp's scenes. `45_validation_expansion_pages.py` now also reads `BANC_validated_197.csv`
for a future full rebuild; its pages 4–10 were not re-rendered here because SMP540 is in both
tables and the existing pages already carry the correct pixels and provenance.

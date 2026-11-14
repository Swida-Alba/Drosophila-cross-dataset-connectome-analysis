# 2026-11-11 — the 6 excluded non-clock BANC neurons under four crop schemes

## Question

Give the 6 BANC neurons page 2's curator coded `wrong typing, excluded` (nothing clock-like
verified, removed from the validated table) the same four framings page 12 gives the retyped
BANC clock neurons — mesh, population, skeleton, block — on a new page inserted directly
after page 12 of `figures/type_mapper-validation-expansion_banc03.pptx` (user, 2026-11-10).

## Inputs

- `user_data/tmvev_banc_unmatched_annotations.csv` + the run folder's
  `pool_categories_annotation.csv`, gated equal by `22.agree`; the 6 are
  `16.token_for('x', verified) == unmatched_excluded`.
- `data/clock_validated_expanded/BANC_validated_197.csv` (the 6 must NOT be in it),
  `neuron_indexes/banc_v888`, `user_data/clock_plate_row_order.csv`.
- `50`'s `midline_measurement.json`; BANC mesh consensus
  `data/raw/skeleton_profiles/type_mapper-full5-banc03/BANC` (0.03, same as the deck).

## Result

- Population 6 rows; borrowed blocks {'LPN': 'block-dorsal', 'DN1pC': 'block-dorsal', 'DN1pE': 'block-dorsal', 's-CPDN3A': 'block-wide', 's-CPDN3D': 'block-dorsal'}; grey #7f7f7f, neuron alpha 0.8.
- 24 crops; worst midline drift 0 px (floor 6.0).
- RELOCATE run: a `52` rebuild had appended its pages ahead of this one (position 11); this run moved it back to 13, directly after the BANC groups page. No render, no crops — the page's pixels and their gates are the inserting run's (same-folder previous run).
- Picture digests moved as a block; previews {'12.png': '11.png', '13.png': '12.png'} shifted byte-identical, a fresh 13.png drawn from the placed slide (`28.preview_slide`, whose text style differs slightly from the canvas-built previews of the sibling pages), every other preview byte-identical.
- Pre-run deck + previews archived at `archive/2026-11-11_superseded/131331/figures/type_mapper-validation-expansion_banc03.pptx`.

## Gates

- The 6 ids still derive through `22.agree` + `16.token_for`, stay absent from the 197
  table, and exist in banc_v888 (the population gate runs on every relocate too).
- The move is gated: page count unchanged, the page lands directly after the BANC
  groups page, every page's ordered picture digests equal its pre-move list at the
  shifted position, `05.check_geometry` clean, previews outside the moved span
  byte-identical.

## Caveats

- The block is borrowed from the mapper's claimed letter; the neuron settles nothing.
- The page title is foreign to `52`, so a full `52` rebuild relocates it — run order
  52 -> 246 (this script relocates it back and repairs the previews).
- DROCAT c837443 dirty (working figure, not quotable).

## Reproduction

```bash
python analysis/246_excluded_nonclock_crop_page.py --stamp 20261110_215200
```

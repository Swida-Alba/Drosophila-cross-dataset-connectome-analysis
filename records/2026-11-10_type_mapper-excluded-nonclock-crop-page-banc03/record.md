# 2026-11-10 — the 6 excluded non-clock BANC neurons under four crop schemes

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
- Deck 19 -> 20 pages; new page at 13 (after `type_mapper crop schemes — BANC groups, 8 rows x 4 crop schemes`), 24 pictures; pre-existing pages' pictures unchanged.
- Previews 1-12 byte-identical; old 13-19 renamed 14-20 byte-identical; new 13.png.
- Pre-run deck + previews archived at `archive/2026-11-10_superseded/215957/figures/type_mapper-validation-expansion_banc03.pptx`.

## Gates

- The 6 ids derive through `22.agree` + `16.token_for`, are absent from the 197 table, exist
  in banc_v888, and each claimed letter resolves to one borrowed block.
- The render is certified at alpha 0.8 / BANC / 6 layers; each profile's midline within the
  noise floor.
- Containment is NOT gated: an excluded neuron is not a member of the clock population, so
  the population/block frames may cut it; the cut is published as `overflow_px`.
- The insert is additive: page count +1, the new page directly after the BANC groups page,
  every pre-existing page's ordered picture digests unchanged at its shifted position, the
  new page embeds exactly its 24 crops, `05.check_geometry` clean.

## Caveats

- 0 of 6 rows are cut by a population/block frame (expected for non-members): none.
- The block is borrowed from the mapper's claimed letter; the neuron settles nothing.
- The page title is foreign to `52`, so a full `52` rebuild relocates it — run order 52 -> 246.
- DROCAT c837443 dirty (working figure, not quotable).

## Reproduction

```bash
python analysis/246_excluded_nonclock_crop_page.py --stamp 20261110_215200 --skip-render
```

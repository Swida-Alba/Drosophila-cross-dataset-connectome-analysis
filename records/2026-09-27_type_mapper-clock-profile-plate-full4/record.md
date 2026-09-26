# 2026-09-27 — clock profile plate, revision full4 (s-CPDN3 reordered)

**What changed:** one line of curation, no pixels. `user_data/clock_plate_row_order.csv`
rows 17–21 now read **s-CPDN3A, s-CPDN3D, s-CPDN3B, s-CPDN3C, s-CPDN3E** instead of
alphabetical A–E; the other 16 rows are untouched. The s-CPDN3 sub-order is a
presentation choice, so it lives in the plate CSV and not in the group manifest.

**Command:** `05 --stamp full4 --single-page`. The 63 renders under
`data/raw/skeleton_profiles/type_mapper-full4/` and the 21-group manifest were not
touched, so 04's ~500 s was not paid again.

## Measured

Read back from the saved deck, not from the planner: 1 slide, 210 × 297 mm, **63
pictures** in 21 bands of 3, column lefts 80.7 / 104.7 / 132.4 mm, heights
male-CNS 12.81 = FAFB 12.81 > BANC 9.79 (centred in the row), widths 22.01 /
25.73 / 30.88 mm, row pitch 13.06 mm (0.25 mm male-CNS gap), last bottom 287.0 mm,
`shapes_overflowing_page: []`. Identical to the 2026-09-26 full4 deck in every
dimension — only the band assignment moved, which is what a compose-only change
must produce.

**Content, not just labels:** every embedded picture blob was SHA-1 matched against
its cropped-and-resampled intermediate
(`data/processed/type_mapper-plate_cells_full4/px_<COL>_<TYPE>.png`), then each band
was checked to hold exactly the three cells of its own labelled type in
male-CNS → FAFB → BANC order. 63/63 match. A label sitting on the wrong row would
have failed here even though the geometry looked right.

**Counts re-summed from the row labels:** male-CNS 204, FAFB 242, BANC 198 — the
claim set is unchanged by a reorder, as it must be. The s-CPDN3 block is
31/38/30, 25/37/39, 22/25/16, 16/32/20, 24/25/17 in the new order.

Inspected as `figures/type_mapper-clock_profile_plate_1.png`: the five s-CPDN3 rows
carry five distinct arbours in the requested order (A brown, D teal, B pink,
C olive, E dark blue), the three columns stay separable by mesh tint, and nothing
is cut at a frame edge.

## Provenance — a caveat that a clean flag does not settle

`provenance.json` now reads `drocat_sha: f8c2005`, **`drocat_dirty: false`**, where
the 2026-09-26 full4 record read `85ceaf0` / `dirty: true`. Do not read that flip as
this figure becoming quotable:

- The only commit between the render head and the clean head is
  `85ceaf0..f8c2005 = tests/core/test_mapping_validation_homolog_panels.py`, so every
  module on the render path (`visualize_skeleton.py`,
  `comparison/mapping_visualization.py`, `ui/components/type_mapping_panel.py`) is
  byte-identical at f8c2005 to the committed tree at render time.
- But `dirty: true` means the *working tree* held uncommitted edits when 04 ran, and
  git cannot tell us which files those were. If any touched the render path, the
  pixels tie to no commit.

So the composition is now recorded against a clean head while the **renders still
carry the earlier dirty flag**. Settling it needs a full re-run at f8c2005 —
`03 → 04 --skeleton-mode tube --mesh-alpha 0.02 --stamp full5 → 05 --stamp full5
--single-page` (~9 min) — not a compose pass.

## Superseded

`records/2026-09-26_type_mapper-clock-profile-plate-full4/` (the record for the same
renders before the reorder) moved to `archive/2026-09-27_pre-scpdn3-reorder/`, and
the previous deck + preview to `archive/2026-09-27_superseded/002009/figures/` by the
supersede step built into 05. The 09-26 record holds the full4 render timings
(627 neurons / 63 profiles / 500 s) and the mesh-tint probe table, which still
describe the live renders; they are summarised above only where this run re-measured
them.

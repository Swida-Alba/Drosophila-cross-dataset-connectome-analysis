# 56 — top+front pair pages for the banc03 plate copy

**Date**: 2026-10-11 · **Script**: `analysis/56_top_front_plate_pages.py` ·
**DROCAT**: n/a for renders — the run reads pixels and re-renders views from
existing scenes; `provenance.json` records the tree anyway.

## Question

The user, reviewing the banc03 plate copy: "write new pages of 2,3, don't
replace them" — then, asked which pages: **"write pages of the top views +
front views, inserted after the current pages 2 and 3, with the duplicated
front views in pages 2 and 3."**

## Run

- **Top views are not new renders.** `export_individuals_from_html` re-renders
  any view from a scene page's own payload with the dataset's cameras
  (`visualize_skeleton.py:853`; cameras from `dataset_view_cameras`), so each
  column's tops come from the VERY scene folder that produced the page's front
  cells: `type_mapper-full5/FAFB` (the claims column both pages reuse),
  `type_mapper-banc213-banc03/{MCNS,BANC}` (page 2's roster columns),
  `type_mapper-validated2-banc03/{MCNS,BANC}` (page 3's validated columns) —
  5 export passes × 21 types, `views=["top"]`, viewport 1600×900 × scale 2.
- **Cropped by the fronts' own rule**: `05.crop_column`'s unified content
  bounds at `04.content_threshold(column)` (12 everywhere) — the exact
  procedure that cut the front cells; measured top bounds published in the
  log (e.g. `top-roster-MCNS [639, 1166, 921, 2285]`).
- **Composition** (pair height solved at **8.03 mm** from the measured
  aspects, columns re-flowed from x=80.65 to the 205 mm margin): each cell =
  the page's own front cell (re-embedded byte-for-byte) | the top crop, side
  by side; row labels, L|R captions (riding the front images at their
  source-relative offsets) and the title band deepcopied verbatim; the
  title's note line replaced by the pairing note; column headers re-centred
  over their pairs.
- **Insertion**: two new slides appended, then the `sldIdLst` moved — deck
  order 1, 2, **NEW(front|top of 2)**, 3, **NEW(front|top of 3)**, 4..9 →
  **11 pages**. The main deck and the expansion copy are untouched.

## Gates (all green)

- 63 pictures per source page map 1:1 onto 21 rows × 3 columns (row anchors
  from the MCNS column's tops; BANC's +1.5 mm centring offset handled).
- **Row-label populations**: every row's printed "n MCNS / n FAFB / n BANC"
  equals the table behind that page's column (`mcns219_rows` /
  `fafb_circadian_clock` / `banc213_rows` for page 2; `validated_rows` per
  volume for page 3) — the tops therefore carry exactly the cells'
  populations, tied to the page's own print.
- Front embeds byte-identical to their source cells; top embeds
  byte-identical to the crop files; no picture overlaps on the new pages.
- The pre-existing pages' picture-digest multiset unchanged and each original
  page at its mapped new index (2→3, 3→5, 4..9→6..10).
- Previews `{1..11}.png` re-emitted via `28.preview_slide`.

## Notes

- One comparison defect caught by its own diagnostic: the multiset gate
  compared sha-SORTED new-page tuples against shape-ORDER slide tuples —
  fixed by normalising every tuple on both sides (the run's own diff print
  showed only the two new pages differing, in order only).
- The first pass crashed on a dropped constant (`ROWS_TABLES`) after the
  exports — idempotent export caches made the re-run free; the compose path
  was EXECUTED to green (a `--dry-run` cannot reach it, §7).
- Pair height 8.03 mm is 63 % of the source cell height — the cost of
  front|top sharing one row across three volumes at A4 width. The top crops
  keep the fronts' crop rule, so the two views share one framing convention.

## Grade

**Working record**: the deliverable is a deck edit on a tracked file whose
prior generation lives in git history; the top pixels derive from the sibling
banc03 renders (working-grade chain, BANC α 0.03 per column).

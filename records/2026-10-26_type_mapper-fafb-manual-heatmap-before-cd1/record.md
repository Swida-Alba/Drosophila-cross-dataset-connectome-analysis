# 2026-10-26 — FAFB bodyId heatmap before the cd1 extraction

## Question

Regenerate the FAFB bodyId heatmap without the CB4091 cd1 extraction, now
that the manual-group work lives in the MCNS workspace.

## Method

Read the pre-cd1 FAFB annotation table
`manual_groups/data/FAFB_annotations_before_cd1.csv` — 169 neurons in the
pre-135 FAFB heatmap order (c1 28, cd2 26; no cd1). Use the FAFB combined
bodyId matrix and order from the 130 pages, re-order each manual group by
average-linkage on 1 − S, and render the main FAFB filled page with the FAFB
theme.

The current filled assignment table still contains the 20 CB4091 cd1
homologs; the with-cd1 page is preserved separately as
`bodyid_combined_manual_assigned_FAFB_with_cd1_heatmap.html`.

## Result

Main FAFB page (169 cells): APDN3a 4, APDN3b 2, APDN3c 4, APDN3d 2, a1 22,
a2 10, ab1 10, b1 17, **c1 28**, **cd2 26**, d1 7, d2 12, e1 12, e2 13.
There is no cd1 block.

Outputs in `workspaces/mcns_combined_isolate_20261026/manual_groups/figures/`:

- `bodyid_combined_manual_assigned_FAFB_heatmap.html` — main, before cd1.
- `FAFB_bodyid_combined_manual_assigned_ordered.csv`,
  `FAFB_bodyid_combined_manual_assigned_order.csv`.
- `FAFB_before_cd1_heatmap_README.md`.
- `bodyid_combined_manual_assigned_FAFB_with_cd1_heatmap.html` — the 20-cell
  cd1 variant remains.

## Gates — all green

- 169 pre-cd1 rows match the FAFB reference axes exactly.
- No cd1 in the input annotation; all active blocks non-empty.
- All cells are ordered and the HTML exceeds the reference minimum; displayed
  labels are present.
- Headless Chrome screenshot shows c1 28/cd2 26 with no cd1 block.

## Caveats

- This is a display/regeneration of the pre-cd1 assignment, not a deletion of
  the cd1 homolog evidence; the current filled table and with-cd1 page keep
  the 20 targets.
- The FAFB skeleton scene remains the with-cd1 variant; this change only
  affects the FAFB heatmap.
- The manual-group work now lives under
  `workspaces/mcns_combined_isolate_20261026/manual_groups/`; previous record
  paths are historical.

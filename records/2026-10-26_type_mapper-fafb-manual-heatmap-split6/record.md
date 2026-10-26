# 2026-10-26 — FAFB bodyId heatmap with the C/D six-way split

## Question

Show the current FAFB bodyId combined heatmap after the user split the old
FAFB `c1` group into `c101 / c102 / c103` and the old `cd2` group into
`cd201 / cd202 / cd203` (169 cells, no cd1).

## Method

Read `manual_groups/data/FAFB_annotations_before_cd1.csv`, whose current
group order is already the new six-way order. Take the FAFB combined bodyId
matrix and reference order from the 130 pages
(`data/profiling_and_comparison/figures/bodyid_jaccard_apdn3_cpdn3ae/`),
re-order each manual block by average-linkage on 1 − S, and render with the
FAFB theme. Group order is taken from the FAFB annotation itself — the six
split labels are FAFB-only, so the MCNS group order used by script 136 would
drop them.

The pre-split page (`bodyid_combined_manual_assigned_FAFB_heatmap.html`) and
the with-cd1 page (`..._with_cd1_heatmap.html`) are left untouched.

## Result

New page
`manual_groups/figures/bodyid_combined_manual_assigned_FAFB_split6_heatmap.html`
— 169 cells, 18 blocks:

APDN3a 4, APDN3b 2, APDN3c 4, APDN3d 2, a1 22, a2 10, ab1 10, b1 17,
**c101 14, c102 6, c103 8, cd201 10, cd202 6, cd203 10**, d1 7, d2 12, e1 12,
e2 13.

Ordered matrix and order table:
`FAFB_bodyid_combined_manual_assigned_split6_ordered.csv`,
`FAFB_bodyid_combined_manual_assigned_split6_order.csv`.
Figure README: `FAFB_split6_heatmap_README.md`.

## Gates — all green

- 169 annotation rows match the FAFB reference axes exactly.
- No cd1 in the input annotation.
- All six split groups (c101-c103, cd201-cd203) are present.
- Every cell is assigned; the ordered axes cover all 169 cells.
- HTML exceeds the reference minimum; every displayed block label is present.
- Headless-Chrome screenshot shows the 18 row labels, including all six split
  blocks, and the 0–1 combined-similarity colour bar.

## Caveats

- This is a display of the current annotation, not a new group assignment.
- Script 136 is now historical: it expects the old c1/cd2 labels and its
  coverage gate fails against the current six-way annotation. The old page
  and its order CSV preserve the pre-split grouping.
- The FAFB split-6 page uses the same FAFB combined matrix as the earlier
  pages, so the cell values are unchanged; only the block partition and the
  within-block ordering differ.
- BANC keeps the coarse grouping (no c101/cd201 split); the FAFB skeleton
  scene still uses the with-cd1 membership.

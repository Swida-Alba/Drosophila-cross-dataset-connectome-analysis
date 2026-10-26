# 2026-10-26 — rename a3→a2 and repair FAFB margin assignments

> **Manual-group work relocated 2026-10-26 to `workspaces/mcns_combined_isolate_20261026/manual_groups/`; paths below are historical.**

> > **FAFB cd1 superseded 2026-10-26 by `135`:** 20 CB4091 homolog targets from c1/cd2 now form FAFB cd1 (c1 21, cd2 13). The a2 rename, margin moves, BANC counts and MCNS counts here remain current.

## Question

Rename the manual group `a3` to `a2`, and re-assign the FAFB bodyIds that sit
on group margins in the filled heatmap, propagating the corrected FAFB labels
to BANC through the FAFB–BANC mapper.

## Changes

1. **Rename.** `a3` → `a2` in `data/annotations.csv`; the name propagates
   through the MCNS order, intra/inter analysis, cross-dataset tables, manual
   heatmaps and skeleton scenes. The MCNS group is still the same 9 cells
   (SMP229).
2. **FAFB margin repair.** For the 31 FAFB nearest assignments, cells with
   mean margin < 0.02 were checked against the group of their 5 nearest
   neighbours. Eight cells moved:

| bodyId | from | to | mean margin | 5-NN |
|---|---|---|---:|---|
| 720575940610991513 | cd2 | c1 | 0.0020 | c1 3/5 |
| 720575940625956371 | cd2 | c1 | 0.0032 | c1 4/5 |
| 720575940630093100 | ab1 | c1 | 0.0046 | c1 3/5 |
| 720575940638137200 | d2 | c1 | 0.0141 | c1 5/5 |
| 720575940627514267 | c1 | cd2 | 0.0132 | cd2 4/5 |
| 720575940620142203 | b1 | cd2 | 0.0042 | cd2 4/5 |
| 720575940630116601 | ab1 | cd2 | 0.0132 | cd2 5/5 |
| 720575940639791067 | ab1 | d2 | 0.0188 | d2 5/5 |

The full per-cell evidence (including the 10-NN and single nearest neighbour)
is in `fafb_margin_reassignments.csv`.
3. **BANC re-transfer.** The BANC mapper transfer was rerun on the corrected
   FAFB labels. BANC counts changed to c1 12, cd2 31, ab1 3; the other groups
   are unchanged.

## Current group counts

MCNS (171): APDN3a 4, APDN3b 2, APDN3c 4, APDN3d 2, a1 22, **a2 9**, ab1 10,
b1 16, c1 22, cd1 20, cd2 18, d1 8, d2 10, e1 10, e2 14.

FAFB (169): APDN3a 4, APDN3b 2, APDN3c 4, APDN3d 2, a1 22, **a2 10**, ab1 10,
b1 17, c1 28, cd2 26, d1 7, d2 12, e1 12, e2 13.

BANC (126): APDN3a 4, APDN3d 8, a1 28, **a2 3**, ab1 3, b1 13, c1 12, cd2 31,
d1 1, d2 8, e1 7, e2 8.

The intra/inter summary is unchanged apart from the label: combined within
0.3836, between 0.1031, separation +0.2806 (p = 0.001). The a2 row keeps the
same values as the former a3 row.

## Outputs

- `data/annotations.csv` — a2 rename.
- `bodyid_combined_manual_assigned_FAFB_heatmap.html`,
  `bodyid_combined_manual_assigned_BANCv888_heatmap.html` and their
  ordered/order CSVs — current filled heatmaps.
- `manual_group_assignment_filled.csv` — 295 rows, no blanks; a2 labels.
- `fafb_margin_reassignments.csv` — the eight moves and evidence.
- `analysis/132_fafb_banc_manual_group_assignment.py` — margin-capable
  regeneration.
- Skeleton scenes regenerated with a2 and the corrected groups:
  `manual_groups_MCNS.html` (171 / 15 groups),
  `manual_groups_FAFB.html` (169 / 14), `manual_groups_BANC.html`
  (126 / 12). Current sizes/hashes:
  MCNS 15,115,878 B /
  `0c20e1309af71b537edbddbc7279a6e4e70a4113de4e49fcaf0fcc21b2d2028b`;
  FAFB 13,999,217 B /
  `c7d8d7580b625eb4154b92f9f0c1d0e11065292f64a6e4c75aba96990f984a55`;
  BANC 25,393,678 B /
  `4b3922cd53873aaba76700b45d7b06cb44d15b223f729a576eeb986d1f811f72`.
- Workspace report and README updated to a2 with a dated update section.

The 131 explicit-unmapped pages were also regenerated with a2; the
explicit-unmapped membership is unchanged apart from the rename.

## Gates — all green

- Annotation rename leaves 171 MCNS rows and 15 groups; no a3 remains.
- All 169 FAFB and 126 BANC rows assigned; filled table has 295 rows and no
  blank group.
- Eight margin moves have a recorded rule/evidence; no other nearest cell
  moved.
- FAFB/BANC filled heatmaps and all three tree scenes contain the current
  group labels, including a2.
- The tree panel was re-checked in a non-WebDriver browser; a2 appears with
  its counts.

## Caveats

- The margin rule is a local 5-NN heuristic at a 0.02 mean-margin cutoff, not
  an independent biological classification. The eight moves are listed for
  review and reversal.
- BANC labels follow the corrected FAFB labels through the mapper; they are
  still type-level/mapper-based, not one-to-one bodyId homology.
- The 131–133 records remain historical; this record gives the current
  labels/counts. Their page outputs were regenerated in place.
- Scene HTMLs are large untracked renders; the hashes above are the current
  files.

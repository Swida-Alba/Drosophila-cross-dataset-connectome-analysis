# 2026-10-26 — FAFB and BANC combined heatmaps by manual MCNS-group mapping

> **Manual-group work relocated 2026-10-26 to `workspaces/mcns_combined_isolate_20261026/manual_groups/`; paths below are historical.**

> **Superseded 2026-10-26 by `134`:** the `a3` group was renamed `a2`; eight FAFB low-margin cells were reassigned and the BANC mapper transfer was rerun. Current labels, counts and scene hashes are in `records/2026-10-26_type_mapper-manual-group-a2-margin-repair/`.

## Question

Plot two bodyId-level combined-similarity heatmaps — FAFB and BANC — with
the current manual MCNS groups as blocks rather than the broad reference
types.

## Method

For each dataset, use the fine (and BANC manual SMP217) counterparts from
`outputs/03_cross_dataset_groups/{fafb,banc}_group_members.csv` to assign
each bodyId of the reference population to one current manual MCNS group.
BodyIds with only broad or homolog evidence are **not** forced into a group;
they form an explicit `unmapped` block.

The matrix and combined score are exactly those of the 130 pages:

```
S = (Jaccard + (rank_union + 1) / 2 + cosine) / 3
```

Each manual block (and `unmapped`) is ordered by average-linkage clustering on
1 − S. `unmapped` is placed last. Pages use the dataset-theme 0..1 ramp.
Blocks smaller than four cells keep their frames but are not tick-labelled;
x-axis block labels are hidden and the y-axis carries the labels.

## Assignment coverage

| dataset | mapped | unmapped | active manual groups |
|---|---:|---:|---|
| FAFB | 138 / 169 | 31 | 14 |
| BANCv888 | 91 / 126 | 35 | 11 |

FAFB blocks: APDN3a 4, APDN3b 2, APDN3c 4, APDN3d 2, a1 22, a3 10,
ab1 10, b1 17, c1 14, cd2 17, d1 7, d2 4, e1 12, e2 13, unmapped 31.

BANCv888 blocks: APDN3a 4, APDN3d 1, a1 28, a3 3, ab1 3, b1 13, c1 3,
cd2 20, d1 1, e1 7, e2 8, unmapped 35.

Missing blocks mean no bodyId-level fine counterpart in that dataset:
**cd1 (CB4091)** has none in either dataset; **APDN3b/APDN3c, cd1 and d2**
have none in BANC. Broad-only and homolog-only cells remain in `unmapped`.

## Outputs

`data/profiling_and_comparison/figures/bodyid_jaccard_apdn3_cpdn3ae/`:

- `bodyid_combined_manual_FAFB_heatmap.html`
- `bodyid_combined_manual_BANCv888_heatmap.html`
- `FAFB_bodyid_combined_manual_ordered.csv`,
  `BANCv888_bodyid_combined_manual_ordered.csv`
- `FAFB_bodyid_combined_manual_order.csv`,
  `BANCv888_bodyid_combined_manual_order.csv`
- `manual_group_assignment.csv` — per-bodyId group and mapped/unmapped status.
- `combined_manual_mapping_README.md`

The 130 reference-block pages and the single-metric pages are unchanged.

## Gates — all green

- 03 group membership is present and covers all reference bodyIds once or as
  unmapped.
- No bodyId is assigned to two manual groups.
- Ordered matrices match the 130 combined matrices.
- All displayed block labels (blocks with at least four cells) and
  `unmapped` are present in the HTML; labels for smaller blocks are
  intentionally suppressed in the plot.
- Headless Chrome screenshots verified both pages, the block frames and the
  0..1 colour bars.

## Caveats

- The mapping is type-level, not a one-to-one bodyId homolog pairing. FAFB and
  BANC fine-group populations differ from the MCNS group sizes, so block sizes
  are not expected to match the MCNS heatmap.
- Broad and homolog evidence (notably CB4091) is disclosed in the 03 report
  and is deliberately not used to fill blocks; those cells sit in `unmapped`.
- `unmapped` is a data-quality block, not a biological group.
- Small blocks (<4 cells) are framed but unlabelled; the order CSVs and
  assignment table list every block's membership.
- These are intra-dataset matrices, not a cross-dataset FAFB–BANC comparison.

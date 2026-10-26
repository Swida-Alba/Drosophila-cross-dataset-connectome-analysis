# 2026-10-26 — MCNS bodyId Jaccard heatmap with s-CPDN3C+D combined

## Question

Write a new version of the MCNS bodyId Jaccard heatmap with s-CPDN3 grouped as **A, B, C+D, E**:
merge C and D into one block and cluster inside the merged block.

## Method

Read the reference `bodyid_jaccard_apdn3_cpdn3ae/MCNS_bodyid_jaccard_ordered.csv` and its order.
Assign every axis to APDN3, s-CPDN3A, s-CPDN3B, **s-CPDN3C+D**, or s-CPDN3E. For each block,
reorder its neurons by average-linkage hierarchical clustering on 1 − Jaccard; concatenate the
blocks in the order APDN3 → A → B → C+D → E. Render with the same vispath heatmap backend as the
reference (white → MCNS-theme/Jaccard-red ramp, dotted block frames, label toggle, square cells,
pinned margins).

APDN3 is retained as the separate leading reference block. The merged C+D block clusters all 75
neurons together, not C followed by D.

## Block sizes

| block | neurons |
|---|---:|
| APDN3 | 12 |
| s-CPDN3A | 37 |
| s-CPDN3B | 23 |
| **s-CPDN3C+D** | **75** |
| s-CPDN3E | 24 |
| total | 171 |

## Outputs

`data/profiling_and_comparison/figures/bodyid_jaccard_apdn3_cpdn3ae/`:

- `bodyid_jaccard_MCNS_CD_combined_heatmap.html` — new interactive heatmap.
- `MCNS_bodyid_jaccard_ordered_CD_combined.csv` — reordered 171 × 171 matrix.
- `MCNS_bodyid_order_CD_combined.csv` — axis order with group labels.
- `CD_combined_README.md` — short file note.

The reference page and its A–E ordering are unchanged.

## Gates — all green

- Four s-CPDN3 blocks are A 37, B 23, C+D 75, E 24; APDN3 is 12.
- The ordered matrix is 171 × 171.
- Every block is internally clustered; the C+D block is one cluster.
- The HTML is above the reference minimum size and carries all five block labels.
- A headless Chrome screenshot shows all five block labels and the C+D block frame.

## Caveats

- The C+D merge is a display grouping; C and D remain separate labels in the source table.
- Display order uses average linkage on 1 − Jaccard, the reference heatmap's ordering rule.
- APDN3 is kept as a separate leading block rather than dropped or merged.

# 2026-10-26 — MCNS bodyId combined Jaccard + rank-union + cosine heatmap

## Question

Add a combined version of the s-CPDN3C+D heatmap that averages **Jaccard,
rank-union and cosine at 1/3 each**, using the original profiling data.

## Method

All three components are read from the original 21-type MCNS profiling run
(`intra_dataset/male-cns_v1_0/results/`):

- `bodyid_similarity_jaccard_overall.csv`
- `bodyid_similarity_rank_corr_union_overall.csv`
- `bodyid_similarity_cosine_overall.csv`

Axes are mapped by bodyId to the reference order; all 171 neurons match. The
raw Jaccard values reproduce the 125 C+D-combined Jaccard page exactly.

**Combination rule.** Jaccard and cosine are already similarities in [0,1].
Rank-union is a signed correlation in [-1,1] with a strongly negative
off-diagonal baseline, so it is affine-mapped to [0,1] first:

```
S = (Jaccard + (rank_union + 1) / 2 + cosine) / 3
```

This keeps equal 1/3 weights on a common similarity scale. A raw mean without
the mapping is reported as a sensitivity row only: it is negative for 25,702
of 29,070 off-diagonal pairs (median −0.195), so it would be dominated by
rank-union's negative scale rather than being an equal visual mixture.

Each block (APDN3, A, B, C+D, E) is ordered by average-linkage clustering on
1 − combined similarity and rendered with the reference vispath backend
(white → theme/Jaccard endpoint, dotted block frames, label toggle, square
cells, pinned margins). C and D are merged before clustering; APDN3 remains a
separate leading block.

## Component audit (off-diagonal, 171 × 171)

| metric | min | median | mean | max | negative pairs |
|---|---:|---:|---:|---:|---:|
| Jaccard | 0.000 | 0.060 | 0.082 | 0.732 | 0 |
| Rank-union | −0.866 | −0.720 | −0.657 | 0.769 | 28,232 |
| Rank-union mapped to [0,1] | 0.067 | 0.140 | 0.171 | 0.884 | 0 |
| Cosine | 0.000 | 0.065 | 0.127 | 0.983 | 0 |
| **Combined** | **0.022** | **0.091** | **0.127** | **0.856** | **0** |
| Raw untransformed mean (sensitivity) | −0.289 | −0.195 | −0.149 | 0.814 | 25,702 |

Each component has unit diagonal. The combined matrix is symmetric,
unit-diagonal, and stays inside [0,1]. Rank-union is the strongest single
driver of the combined ordering (Pearson/Spearman with the combined values:
.986/.983), followed by cosine (.974/.979) and Jaccard (.953/.931); no single
component is discarded.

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

- `bodyid_combined_MCNS_CD_combined_heatmap.html` — interactive combined page.
- `MCNS_bodyid_combined_ordered_CD_combined.csv` — reordered 171 × 171 matrix.
- `MCNS_bodyid_order_combined_CD_combined.csv` — axis order with group labels.
- `combined_metric_summary.csv` — component/combined distribution audit,
  including the raw untransformed mean.
- `CD_combined_README.md` — updated to describe all four metric pages.

The three single-metric C+D pages and the reference five-block page are
unchanged.

## Gates — all green

- All three components cover 171 axes, are symmetric, and have unit diagonal.
- Raw Jaccard reproduces the 125 C+D page exactly.
- Combined matrix is symmetric, unit-diagonal, and inside [0,1].
- Blocks are APDN3 12 / A 37 / B 23 / C+D 75 / E 24.
- HTML is above the reference minimum size (11,955,316 bytes) and contains
  all five block labels.
- A headless Chrome screenshot shows the five block labels, dotted frames,
  and the 0..1 combined colour bar.

## Caveats

- Equal weights apply after rank-union is mapped from [−1,1] to [0,1]; this
  avoids letting its negative scale dominate the average. The raw mean is a
  sensitivity row, not the page.
- C+D is a display grouping; source C and D labels remain separate.
- Display order uses average linkage on 1 − combined similarity, so this page
  can order neurons differently from the single-metric pages.
- APDN3 is retained as a separate leading reference block.

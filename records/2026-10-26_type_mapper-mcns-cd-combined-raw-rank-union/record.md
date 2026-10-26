# 2026-10-26 — MCNS bodyId combined raw rank-union heatmap

## Question

Use rank-union in its native signed range (−1…1) in the Jaccard + rank-union
+ cosine combination and render the result as a new heatmap.

## Method

The original 21-type MCNS profiling matrices are read and mapped to the
171-neuron reference order exactly as in 127:

- `bodyid_similarity_jaccard_overall.csv`
- `bodyid_similarity_rank_corr_union_overall.csv`
- `bodyid_similarity_cosine_overall.csv`

Rank-union is left untouched and the combined score is the direct
equal-weight mean:

```
S_raw = (Jaccard + rank_union + cosine) / 3
```

The theoretical range is [−1/3, 1]. Each block (APDN3, A, B, C+D, E) is
ordered independently by average-linkage clustering on 1 − S_raw. The page is
rendered on a diverging scale with slate at −1/3, white at 0 and the
theme/Jaccard endpoint at 1 (white stop at 25% of the colour bar). C and D are
merged before clustering; APDN3 stays separate.

This is not a rescaled copy of 127: mapping rank-union as (R + 1)/2 both
shifts and halves it, so the raw and mapped combinations order neurons
differently.

## Distribution (off-diagonal, 171 × 171)

| metric | min | median | mean | max |
|---|---:|---:|---:|---:|
| Jaccard | 0.000 | 0.060 | 0.082 | 0.732 |
| Rank-union (native) | −0.866 | −0.720 | −0.657 | 0.769 |
| Cosine | 0.000 | 0.065 | 0.127 | 0.983 |
| **S_raw combined** | **−0.289** | **−0.195** | **−0.149** | **0.814** |

S_raw is symmetric with unit diagonal and stays inside [−1/3, 1]. **25,702
of 29,070 off-diagonal pairs are negative (88.4%)**: for most neuron pairs
the negative rank-union correlation outweighs the Jaccard/cosine overlap.
Negative values are therefore below-neutral, not invalid.

The S_raw distribution matches the `raw_untransformed_mean` row of
`combined_metric_summary.csv`; the script gates that equality.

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

- `bodyid_combined_raw_MCNS_CD_combined_heatmap.html` — interactive raw page.
- `MCNS_bodyid_combined_raw_ordered_CD_combined.csv` — reordered 171 × 171
  S_raw matrix.
- `MCNS_bodyid_order_combined_raw_CD_combined.csv` — axis order and labels.
- `CD_combined_README.md` — updated to list all five pages and both combined
  rules.

The four earlier pages are unchanged.

## Gates — all green

- The three components cover 171 axes, are symmetric, and have unit diagonal.
- S_raw is symmetric, unit-diagonal, and inside [−1/3, 1].
- The S_raw distribution matches the 127 raw-mean sensitivity row.
- Blocks are APDN3 12 / A 37 / B 23 / C+D 75 / E 24.
- HTML is above the reference minimum size (11,795,682 bytes) and contains
  all five block labels.
- A headless Chrome screenshot shows all five block labels and the diverging
  −0.333…1 colour bar with white at zero.

## Caveats

- Rank-union is used natively, so it has more influence than on the mapped
  combined page; 88% of off-diagonal S_raw values are negative.
- The colour range uses the theoretical minimum −1/3 (the observed minimum is
  −0.289); zero is the neutral point.
- The raw page is clustered independently, so its axis order can differ from
  the mapped combined page.
- C+D is a display grouping; source C and D labels remain separate.
- APDN3 is retained as a separate leading reference block.

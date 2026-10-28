# 2026-10-28 — standalone Jaccard, rank-union and cosine heatmaps

## Question

The canonical 32-type pages show the combined S, and the inter-dataset pages
show only combined S. Provide standalone type-mean heatmaps for each underlying
metric, for both intra-dataset and global inter-dataset comparisons.

## Method

The raw profile comparison is used directly, not through combined S:

- Jaccard: `|A∩B| / |A∪B|`.
- rank union: the **raw signed** rank-union value; no `(r+1)/2` transform.
- cosine: cosine of the profile vectors.

Intra-dataset pages average within-dataset cell pairs in each of MCNS/FAFB/BANC;
the diagonal is the within-type mean over distinct pairs. Global inter-dataset
pages pool both orientations over all three dataset pairs, with the diagonal
equal to the cross-dataset same-type mean. No within-dataset pair enters the
global pages.

## Pages

| scope | Jaccard | rank union | cosine |
|---|---|---|---|
| MCNS intra | `MCNS_32type_jaccard_intra_heatmap.html` | `MCNS_32type_rank_union_intra_heatmap.html` | `MCNS_32type_cosine_intra_heatmap.html` |
| FAFB intra | `FAFB_32type_jaccard_intra_heatmap.html` | `FAFB_32type_rank_union_intra_heatmap.html` | `FAFB_32type_cosine_intra_heatmap.html` |
| BANC intra | `BANC_32type_jaccard_intra_heatmap.html` | `BANC_32type_rank_union_intra_heatmap.html` | `BANC_32type_cosine_intra_heatmap.html` |
| global inter | `32type_interdataset_global_jaccard_heatmap.html` | `32type_interdataset_global_rank_union_heatmap.html` | `32type_interdataset_global_cosine_heatmap.html` |

## Observed type-mean ranges

| scope | Jaccard | rank union | cosine |
|---|---|---|---|
| MCNS intra | 0.000–0.720 | −0.857–0.820 | 0.000–0.973 |
| FAFB intra | 0.000–0.647 | −0.858–0.774 | 0.000–0.951 |
| BANC intra | 0.000–0.613 | −0.856–0.752 | 0.000–0.930 |
| global inter | 0.000–0.258 | −0.856–−0.052 | 0.000–0.644 |

Ranges are over type means, not bodyId pairs. All global rank-union means are
negative, so the global rank page uses only the blue side of the signed scale.

## Display domains

| scope | Jaccard | rank union | cosine |
|---|---|---|---|
| intra | white → Jaccard red 0–1 | blue → white → red −1…1 | white → blue 0–1 |
| global inter | white → Jaccard red 0–0.3 | blue → white → red −1…1 | white → blue 0–0.7 |

Global Jaccard/cosine use the narrower domains because their cross-dataset
values are lower; the matrices themselves are not clipped. Every page has type
labels on both axes, no per-cell dashed frames, and hidden clustering controls.

## Files

- Nine intra matrices: `similarity/{dataset}_32type_{metric}_intra_mean.csv`.
- Three global matrices: `similarity/32type_interdataset_global_{metric}_mean.csv`.
- `figures/32type_metric_heatmaps_README.md`.
- `32type_metric_heatmaps_manifest.json` (ranges, domains, page hashes).

## Gates — all green

- 12 pages; 32 dictionary-order labels and the metric label on each.
- Nine intra matrices and three global matrices are 32 × 32 in dictionary order.
- Intra matrices are symmetric; global metric matrices are symmetric.
- Jaccard/cosine stay 0–1; rank union stays −1–1; global rank union is all
  negative.
- No per-cell dashed frames.

## Caveats

- The intra diagonal is within-type mean over distinct pairs; the global inter
  diagonal is cross-dataset same-type mean. Do not compare the two diagonals as
  the same quantity.
- BANC connectivity is reference only; BANC pairs are included in the global
  pages.
- Inter-dataset partner-type vocabularies are dataset-native and not
  harmonised, so global values are relative profile overlap, not a calibrated
  biological correspondence.
- Global Jaccard/cosine pages use 0–0.3/0–0.7 display domains; a value's colour
  is not comparable to an intra 0–1 page without reading the colorbar.

## Reproduction

```
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/216_metric_heatmaps.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/217_write_metric_heatmap_record.py
```

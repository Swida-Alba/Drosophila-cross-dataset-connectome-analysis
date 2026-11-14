> **Refreshed after the final 2026-10-28 reassignment and c2 rename.** The twelve pooled-profile pages and matrices were regenerated; the current run manifest reflects the final labels and memberships.

# 2026-10-28 — pooled-type-profile metric heatmaps

> **Revised** from the first standalone metric pages. Those averaged
> per-neuron top-25 profiles; this version follows the
> Similarity > Connectivity > Comparison backend: one **pooled profile per
> type**, all adjacencies at the synapse floor, mapper-standardized for
> inter-dataset comparison.

## Question

Provide standalone Jaccard, rank-union and cosine heatmaps for the canonical
32-type taxonomy, both intra-dataset and inter-dataset, using the same
type-level comparison path as the DROCAT Comparison backend.

## Method

For each dataset, every clock type's **pooled profile** sums all adjacencies of
its member neurons at **≥3 synapses** (no top-25 truncation), grouping partners
by type. Profiles are built with
`ProfileComparator.build_pooled_type_profiles`.

- Intra: pooled profiles are compared within the dataset without a mapper.
- Inter: dataset-specific pooled profiles are standardized through the DROCAT
  cross-dataset type mapper (`get_type_mapper`) before comparison.
- One comparison per type pair; Jaccard/cosine/rank-union are read from
  `batch_compare_cross_dataset`.
- Intra diagonal is the self-comparison (1.0 in the CSV) and is masked on the
  page so the type-pair structure remains visible.
- Global inter cells average the two directions and the three dataset pairs;
  each cell is one type-level comparison per direction/pair.

## Pages

| scope | Jaccard | rank union | cosine |
|---|---|---|---|
| MCNS intra | `MCNS_32type_jaccard_intra_heatmap.html` | `MCNS_32type_rank_union_intra_heatmap.html` | `MCNS_32type_cosine_intra_heatmap.html` |
| FAFB intra | `FAFB_32type_jaccard_intra_heatmap.html` | `FAFB_32type_rank_union_intra_heatmap.html` | `FAFB_32type_cosine_intra_heatmap.html` |
| BANC intra | `BANC_32type_jaccard_intra_heatmap.html` | `BANC_32type_rank_union_intra_heatmap.html` | `BANC_32type_cosine_intra_heatmap.html` |
| global inter | `32type_interdataset_global_jaccard_heatmap.html` | `32type_interdataset_global_rank_union_heatmap.html` | `32type_interdataset_global_cosine_heatmap.html` |

## Observed off-diagonal ranges (intra) and global values

| scope | Jaccard | rank union | cosine |
|---|---|---|---|
| MCNS intra | 0.000–0.536 | −0.852–0.563 | 0.000–0.965 |
| FAFB intra | 0.004–0.423 | −0.842–0.324 | 0.000–0.849 |
| BANC intra | 0.000–0.421 | −0.869–0.373 | 0.000–0.924 |
| global inter | 0.002–0.334 | −0.832–0.151 | 0.000–0.840 |

Global diagonal/off-diagonal means: Jaccard **0.238 / 0.075**, rank union
**−0.083 / −0.590**, cosine **0.544 / 0.083**. The global diagonal is the
same-type cross-dataset value, not self-identity.

## Display domains

- Jaccard: white → Jaccard red, 0–0.6.
- cosine: white → blue, 0–1.
- rank union: raw signed blue → white → red, −1…1.

The intra self-diagonal is masked on the page; the CSV keeps 1.0. Global pages
show the full symmetric matrix.

## Files

- Nine intra matrices: `similarity/{dataset}_32type_{metric}_intra_mean.csv`.
- Three global matrices: `similarity/32type_interdataset_global_{metric}_mean.csv`.
- `figures/32type_metric_heatmaps_README.md`.
- `32type_metric_heatmaps_manifest.json` (method, mapper, ranges, domains,
  hashes).

## Gates — all green

- 12 pages; 32 dictionary-order labels and the metric label on each.
- Nine intra + three global matrices, 32 × 32, dictionary order.
- Intra matrices symmetric with self-diagonal 1.0; global matrices symmetric
  and not self-identity.
- Rank union within −1…1; Jaccard/cosine within 0–1.
- No per-cell dashed frames.

## Caveats

- The first version of these pages averaged per-neuron top-25 profiles and did
  not follow the Comparison backend; it is superseded by this record.
- Intra diagonal is self-comparison and is masked on the page; off-diagonal
  cells are the type-pair values.
- Global inter diagonal is same-type cross-dataset similarity; the cell
  averages both directions and all three dataset pairs.
- The DROCAT mapper standardizes partner types for inter-dataset comparison.
  Without it, native type names are not comparable.
- BANC connectivity is reference only.
- rank union is raw and signed; negative values are valid, and the global
  rank-union matrix is not forced positive.

## Reproduction

```
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/216_metric_heatmaps.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/217_write_metric_heatmap_record.py
```

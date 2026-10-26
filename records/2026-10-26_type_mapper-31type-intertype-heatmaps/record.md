> Per-cell dashed outlines removed by `2026-10-26_type_mapper-31type-intertype-no-cell-frames/`.

# 2026-10-26 — 31-type inter-type similarity heatmaps

## Question

Write inter-type similarity heatmaps for the 31-type clock annotation.

## Method

- For each dataset, score every pair of profiled clock bodyIds from the
  original profiles with S = (Jaccard + (rank_union + 1)/2 + cosine)/3.
- Aggregate to a 31 × 31 type-mean matrix: off-diagonal = mean over all
  cell pairs between the two types; diagonal = within-type mean over distinct
  pairs.
- Render one vispath `VisConnMatInteractive` page per dataset, types on both
  axes, 0–1 combined-similarity ramp.
- The full bodyId matrices are saved so the type means are reproducible.

## Result

| dataset | profiled cells | page | bytes | sha256 |
|---|---:|---|---:|---|
| MCNS | 245 | `figures/MCNS_31type_intertype_heatmap.html` | 5,253,033 | `ce7f7e3ef55d…` |
| FAFB | 242 | `figures/FAFB_31type_intertype_heatmap.html` | 5,252,956 | `840ddc1c0e30…` |
| BANC | 197 | `figures/BANC_31type_intertype_heatmap.html` | 5,245,309 | `fea578664494…` |

All 31 types are present on each page, including l-CPDN3. The DN3 subsets
reproduce the existing DN3 matrices to 1e-16 (reference cells 173/171/128).

Data in `similarity/`:

- `{dataset}_allclock_bodyid_combined.csv` — full profiled bodyId matrix.
- `{dataset}_31type_mean_combined.csv` — 31 × 31 type means.
- `{dataset}_31type_counts.csv` — cell/pair counts behind each cell.
- `{dataset}_31type_order.csv` — profiled and annotated counts per type.

## Gates — all green

- 31 types on every page; every type has at least one profiled cell.
- Total profiled cells 245/242/197.
- DN3 subset check vs the existing DN3 matrices: maximum absolute difference
  1e-16.
- BANC excludes only `720575941487532610` (CB3767, no profile).

## Caveats

- These are **type-mean** matrices, not bodyId matrices. The diagonal is the
  within-type mean, so it is not an inter-type quantity; it is kept to show
  within-type cohesion.
- BANC s-CPDN3d2 is a singleton (1 cell), so its within-type diagonal is
  blank.
- BANC s-CPDN3d1 has 8 profiled cells but 9 annotated; the CB3767 cell has no
  profile.
- Off-diagonal means are unweighted by cell count; the counts matrix gives the
  support behind each cell.

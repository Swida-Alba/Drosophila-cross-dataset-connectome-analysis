# 2026-10-21 — floor figures on the refined vector_v2, per-metric hierarchical linkage

## Question

Bring the regrouping floor figures onto the corrected 2026-10-20 vector_v2 matrix, and make the
hierarchical sensitivity cuts use the linkage appropriate to each metric: **complete linkage for
Jaccard and rank-union**, **Ward for vector_v2**. The reference lines stay the current-state
baselines: APDN3's one group before its split, and the mean of the five s-CPDN3 subtype means.

## Inputs

- `standalone_type_comparisons/floor_separation_tests/tables/` — the rebuilt grid from `71`
  (refined vector_v2; 339 rows / 3,120 draws).
- `morphology_comparison_MCNS_FAFB_BANCv888_5th-LNv_…_20261020_212314` — vector_v2, all three
  volumes.
- `morphology_comparison_MCNS_FAFB_BANCv888_5th-LNv_…_20261018_170756` — NBLAST, table-only.
- `figures/bodyid_jaccard_apdn3_cpdn3ae/` — the ordered bodyId Jaccard matrices behind the
  reference lines.

## Changes

- `analysis/73_custom_figures.py` `_profiling_store()` reads vector_v2 from the refined suite and
  NBLAST from the last run that emits it, aligning both by bodyId. A morphology run is accepted
  only when all three volumes carry the matrix.
- `_hierarchical_groups()` now uses `LINKAGE_BY_METHOD = {jaccard: complete, rank_union:
  complete, vector_v2: ward}`. The within-type heatmap ordering is a separate display rule and
  stays average.
- `--stages hier` recomputes the hierarchical table with that mapping (43,560 rows) and redraws
  the violin; `--reuse-hier` redraws a stored table.
- `_reference_line_values()` returns APDN3 all 12 neurons as one group (0.195 / 0.202 / 0.146)
  and s-CPDN3A-E as the mean of its five current subtype means (0.176 / 0.178 / 0.099).
- Each panel prints the 2-neuron share and the mean range of those groups.

## Results

APDN3 MCNS, k=4 — the case where the heatmap's four groups are recovered:

| Method | Hierarchical linkage | Mean group Jaccard | Min | Max |
|---|---|---:|---:|---:|
| jaccard | complete | **0.590** | 0.460 | 0.703 |
| rank_union | complete | **0.590** | 0.460 | 0.703 |
| vector_v2 | Ward | **0.590** | 0.460 | 0.703 |

All three now recover the four subtypes exactly, so their Jaccard group means are identical. The
four subtypes' **vector_v2** within-group mean is 0.804 (0.667–0.873); the violin's y-axis is
Jaccard, which is why the 0.804 heatmap value does not appear there.

FAFB and BANC do not recover the connectivity-assigned APDN3 subtypes at k=4: vector_v2 gives
0.386 (min 0.123) and 0.222 (min 0.125), while jaccard/rank-union give 0.582 and 0.341. That is a
real morphology/connectivity disagreement in the cross-dataset transfer, not a linkage artifact.

### 2-neuron groups and the tails

With the per-metric linkage the s-CPDN3 pairs drop sharply versus average linkage:

| Panel | 2-neuron share | Their mean range |
|---|---|---|
| APDN3 MCNS / FAFB / BANC | 60% / 58% / 62% | 0.04–0.73 / 0.05–0.74 / 0.07–0.51 |
| s-CPDN3A-E MCNS / FAFB / BANC | 5% / 8% / 28% | 0.03–0.67 / 0.02–0.41 / 0.00–0.38 |

The remaining tails are still the 2-neuron groups; the panel note prints the share and range
rather than filtering them out.

## Outputs

- `data/profiling_and_comparison/figures/floor_scatter/` — the seven floor figures and seven
  filled tables; `group_tests_hierarchical.csv` now carries the per-metric linkage.
- `data/profiling_and_comparison/figures/report.html` — rebuilt notes.
- `records/2026-10-21_type_mapper-custom-figures/run_manifest.json` — `stages: ["hier"]`,
  `hierarchical.linkage_by_method`, and `violin.reference_line`.

## Gates — all green

- Every group/dataset/method/k has ten draws; every filled partition has all groups at least two
  neurons; the hierarchical and no-sampling tables have one row per group.
- The hierarchical table is recomputed with the per-metric mapping; the APDN3 MCNS k=4 means are
  equal across the three methods.
- Reference lines are in [0, 1]; every floor figure is above 50 KB; the report and README
  rebuild; DROCAT `5f3305de`, clean.

## Caveat

NBLAST remains the 2026-10-18 matrix (not plotted). FAFB/BANC vector_v2 clusters do not reproduce
the connectivity-assigned APDN3 subtypes; their lower values are a real disagreement, not the
refined midline failing.

## 2026-10-21 19:45 — direct per-group Jaccard values, no resampling

The KDE violins were being read as data density when they are a Gaussian KDE of
the **k group means at each k** — two values at k=2, six at k=6 — and the
subtitle said "each violin = one group's mean over 10 draws", which was wrong.
Added direct per-group views: one spectral clustering (or one hierarchical cut:
complete for jaccard/rank_union, Ward for vector_v2) per method/k on the full
group; each group is one point at its within-group Jaccard, the short bar is the
mean, and the thin line is ±1 SD. No draws, no KDE.

Files: `floor_scatter_group_values_nosample.png/svg` (spectral) and
`floor_scatter_group_values_hierarchical.png/svg` (hierarchical), with
`group_tests_hierarchical_nosample.csv` storing one row per group. The KDE
violins remain as sensitivity copies and are now labelled as such. The
sampled-violin subtitle was corrected to state that each violin is a KDE of the
k group means, not one group's draw distribution.

## 2026-10-21 19:55 — Seaborn violin trial

Tried Seaborn's violin on the no-resampling per-group tables (spectral and
hierarchical), with `bw_adjust=0.6`, `cut=0`, `density_norm='width'` and
quartiles inside. `density_norm='area'` was tested first and made the high-k
bodies collapse into spikes; width normalisation is legible but still a KDE of
the k group values. The direct per-group point/mean figures remain the primary
view. Files: `floor_scatter_group_violin_seaborn.png/svg` and
`floor_scatter_group_violin_hierarchical_seaborn.png/svg`.

## 2026-10-21 20:00 — APDN3 hierarchical violin spacing halved

In the sampled hierarchical violin only, the APDN3 row's inter-metric offset
and violin width are halved (0.17 → 0.085). The s-CPDN3A-E row, the spectral
and no-sampling violins, and the direct-value figures are unchanged.

## 2026-10-21 20:30 — ECDF trial removed; Seaborn violin refined

The ECDF trial was removed with its plotting function, calls, gates, report
links, figures and run manifest. The Seaborn violin now has a real fill alpha
of 0.35 (`saturation=1.0`, `inner=None`, `linewidth=0`), solid
method-coloured Q1–Q3 and median marks, and the method marker at the group
mean. Both the spectral and hierarchical copies were redrawn from their
stored no-sampling tables; the direct per-group point/mean figures remain
primary.

## 2026-10-21 20:40 — Seaborn APDN3 spacing and mark weights

The mean marker is drawn at alpha 0.6, and the quartile/median lines are
halved to 0.55 (the legend handles match). The APDN3 row uses half the
per-metric spacing and body width (0.325 vs 0.65), matching the manual
hierarchical violin; the s-CPDN3A-E row is unchanged. Both Seaborn copies
were redrawn.

## 2026-10-21 20:52 — Seaborn annotations removed; SVG ticks grouped with axes

The two in-axes reference labels (APDN3 before regrouping / s-CPDN3
five-group mean) are removed; the dashed reference line and its legend entry
remain, so the legends are the only text inside the plot. Both SVGs are
post-processed so each axes carries `x_axis_N`/`y_axis_N` groups holding the
spine plus its tick marks, while `xtick_*`/`ytick_*` keep only the labels.
A before/after render of the regroup is pixel-identical.

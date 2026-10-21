# 2026-10-21 — floor figures on the refined vector_v2, with two reference lines

## Question

Two corrections to the regrouping floor figures. First, the vector_v2 series must use the
corrected 2026-10-20 matrix (side-based midline + FAFB bundle bounds), not the 2026-10-18
standalone matrix the floor grid had been carrying. Second, the dashed reference should reflect
the current analysis state: **APDN3's one-group similarity before its split**, and **the mean of
the five s-CPDN3 subtype means** (not one pooled s-CPDN3 group).

## Inputs

- `standalone_type_comparisons/floor_separation_tests/tables/` — the rebuilt grid from `71`
  (refined vector_v2; 339 rows / 3,120 draws).
- `morphology_comparison_MCNS_FAFB_BANCv888_5th-LNv_…_20261020_212314` — vector_v2, all three
  volumes.
- `morphology_comparison_MCNS_FAFB_BANCv888_5th-LNv_…_20261018_170756` — NBLAST, table-only.
- `figures/bodyid_jaccard_apdn3_cpdn3ae/` — the ordered bodyId Jaccard matrices behind the
  reference lines.

## Changes

- `analysis/73_custom_figures.py` `_profiling_store()` now reads vector_v2 from the refined suite
  and NBLAST from the last run that emits it, aligning both by bodyId. A morphology run is
  accepted only when all three volumes carry the matrix.
- `_reference_line_values()` returns the hybrid reference: APDN3 all 12 neurons as one group
  (0.195 / 0.202 / 0.146), and s-CPDN3A-E as the **mean of its five current subtype means**
  (0.176 / 0.178 / 0.099).
- `--stages floor` regenerated the filled grid, all floor figures, the hierarchical and
  no-sampling violins, the report and the README.

### Linkage choice

**Average linkage is used for all three metrics** (jaccard, rank_union, vector_v2) and for the
within-type heatmap ordering. The theoretical comparison: Ward is the natural fit for vector_v2,
because its ZCA-whitened cosine is proportional to squared Euclidean distance, but it is not
justified for Jaccard or rank-union, whose distances are non-Euclidean. Complete linkage is the
compact-cluster, metric-agnostic alternative. Average is the common non-Euclidean compromise and
keeps the three method series comparable; Ward and complete were evaluated as alternatives and
are not used here. The current `group_tests_hierarchical.csv` and violin are average-linkage
outputs.

## Results

The refined matrix moves the spectral APDN3 MCNS vector_v2 k=4 group mean from **0.379**
(min 0.045) to **0.590** (min 0.460), exactly the four-subtype Jaccard; the four subtypes' own
vector_v2 mean is **0.804**. FAFB/BANC do not recover the connectivity-assigned subtypes at k=4
(ARI 0.161 / 0.337), so their vector_v2 values remain lower.

### Why the vector_v2 marker looked low

1. The violin's y-axis is **Jaccard** for every method; vector_v2 is the clustering input. The
   four subtypes are 0.804 in vector_v2 but 0.590 in Jaccard, and the heatmap shows the former.
2. The screenshot is the **hierarchical sensitivity view**. Average-linkage k=4 gives a different
   partition from the spectral clustering that recovers the four subtypes: hierarchical mean
   Jaccard 0.353 (min 0.138) versus spectral 0.590 (min 0.460).

### The long tails are the 2-neuron groups

The tails are not KDE smoothing or a vector_v2 artifact; they are the small groups the
average-linkage cut creates. Measured over every method and k:

| Panel | 2-neuron share | Their mean range |
|---|---|---|
| APDN3 MCNS / FAFB / BANC | 63% / 58% / 60% | 0.04–0.73 / 0.05–0.74 / 0.06–0.51 |
| s-CPDN3A-E MCNS / FAFB / BANC | 16% / 17% / 55% | 0.03–0.67 / 0.04–0.42 / 0.00–0.33 |

Each panel now prints the share and the range at the bottom centre. Filtering the 2-neuron groups
would remove the tails but hide the weakest partitions the sensitivity view exists to expose, so
the violin is retained and annotated instead.

The final pass was a `--stages hier` redraw of the hierarchical violin and report with that note;
the current `run_manifest.json` is the hier redraw, and the floor-stage manifest is preserved as
`run_manifest-20261021_164034.json`.

The reference lines are unchanged by this rebuild: APDN3 0.195 / 0.202 / 0.146 (one group);
s-CPDN3A-E 0.176 / 0.178 / 0.099 (mean of five subtypes, ranges 0.152–0.206 / 0.148–0.235 /
0.082–0.119).

## Outputs

- `data/profiling_and_comparison/figures/floor_scatter/` — `floor_scatter.{png,svg}`,
  `floor_scatter_swarm.{png,svg}`, `floor_scatter_group_swarm.{png,svg}`,
  `floor_scatter_group_mean.{png,svg}`, `floor_scatter_group_violin.{png,svg}`,
  `floor_scatter_group_violin_hierarchical.{png,svg}`,
  `floor_scatter_group_violin_nosample.{png,svg}`, and the seven filled tables.
- `data/profiling_and_comparison/figures/report.html` — rebuilt floor notes.
- `records/2026-10-21_type_mapper-custom-figures/run_manifest.json` — `stages: ["floor"]`,
  `violin.reference_line` with every per-dataset value.

## Gates — all green

- Every group/dataset/method/k has ten draws; every filled partition has all groups at least two
  neurons; the hierarchical and no-sampling tables have one row per group.
- The APDN3 reference is the one-group Jaccard from the same matrix; the s-CPDN3 reference is the
  mean of the five current subtype means; both are in [0, 1].
- Every floor figure is above 50 KB; the report and README rebuild; DROCAT `5f3305de`, clean.

## Caveat

NBLAST remains the 2026-10-18 matrix (not plotted). FAFB/BANC vector_v2 clusters do not reproduce
the connectivity-assigned APDN3 subtypes; their lower k=4 values are a real
morphology/connectivity disagreement, not the refined midline failing.

## 2026-10-21 16:33 — vector pages rerun on the clock-population midline

The FAFB vector_v2 cache was rebuilt on the clock-population gap midline **531,828 nm** (DROCAT
`17483281`; suite `clock_midline_v8_v2`), replacing the 523,665 nm whole-brain side estimate.
`--stages vector` regenerated the APDN3 + s-CPDN3A-E bodyId vector pages: the FAFB order and matrix
changed (within-subtype APDN3 V2 now 0.804 / 0.618 / 0.723 / 0.756, whole 0.591; earlier 0.598 /
0.331 / 0.397 / 0.357, whole 0.373), while MCNS/BANC values are unchanged. The floor stage was then
rerun at 16:51 on the same clock-midline matrix (`71` at 16:42), so the floor tables and figures now
carry the new vector_v2 series as well. The 16:27 rebuild's manifest is preserved as
`run_manifest-20261021_162733.json`; the caveat above about morphology clusters not reproducing the
APDN3 subtypes was measured on the older plane and is not carried forward.

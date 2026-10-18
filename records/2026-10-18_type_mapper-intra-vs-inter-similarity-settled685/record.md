# 58 — the per-type cohesion census re-run on the aligned generation: the 1,197 verdicts reproduce

**Date**: 2026-10-18 17:43 → 17:53 · **Script**: `analysis/58_intra_vs_inter_type_similarity.py --stamp settled685` ·
**DROCAT**: `d563b940722359ec35322a1a01738c0529b7c489` on `v4.5.0`, **`drocat_dirty: false`** ·
**Grade**: **quotable**.

## Question

For each of the 21 settled clock types, in each volume and under each similarity
definition: is its within-type neuron–neuron similarity significantly above its
between-type similarity — tested by a label permutation with the block sizes held
fixed (20,000 draws, one seeded stream per cell), BH over the 21 types of one
cell, and each type tested twice on the same permutations (`delta` and
`auc_vs_whole_matrix`), then twice more against the population baseline?

## Inputs — the aligned generation

- Connectivity: `profiling_…_20261018_170625/` (the custom article lane; the
  tier-0 folder `…170631` was skipped and named).
- Morphology: the **one suite folder**
  `morphology_comparison_MCNS_FAFB_BANCv888_…_20261018_170756/` —
  `intra_dataset/<VOL>/bodyid_level/bodyid_similarity_{vector_v2,nblast}.csv`
  and `cross_dataset/<SRC>_to_<TGT>/results/morph_bodyid_matrix.csv`.
- `58` now resolves both morphology methods inside the one suite folder; the
  per-`(volume, method)` discovery of the seven-folder generation is gone.

## Results — identical to the 2026-10-13 census

**57 cells × 21 types = 1,197 rows: 1,093 cohesive, 85 not-significant, 19
intra-not-above-inter; 25 of 57 cells carry at least one failing type.** By
lane: connectivity **921/945**, morphology **69/126** (`vector_v2` 53/63 =
20/12/21; NBLAST 16/63 = 5/5/6), morphology_cross **103/126**. The primary
connectivity cell (`jaccard_overall`) is 63/63 cohesive. Failures turn on `auc`
alone 51, both tests 49, `delta` alone 4. Comparator swap: 79 of 104 failures
still fail against the population baseline, while only 4 of 1,093 passes lose
significance. The backend-fold cross-check passes on the 36 jaccard /
weighted-jaccard / cosine cells (max 7.8e-16) and keeps the 9 `rank_corr` cells
as a bound (max |Δ| 0.1388, `profile_comparator.py:12707`).

The 2026-10-13 generation's BANC label movement (the `5b0ce822` mixed-type
partner fold) and the MCNS NBLAST ≤ 1e-3 numeric noise **do not change a single
verdict**; the tables' `source_matrix` paths now point into the one suite folder.

## Deliverables — all gates green (ten)

`data/profiling_and_comparison/similarity_statistics/tables/`:
`similarity_per_cell_per_type.csv` (1,197 rows), `not_cohesive_types.csv`,
`summary_by_type.csv`, `summary_cross_by_label.csv`, `metric_audit.csv`,
`comparator_swap_by_cell.csv`. `statistics_manifest.json` pins the six table
hashes and the 57 input digests; `provenance.json` the clean head.

## Decisions

- The 2026-10-13 `58` record is superseded and archived under
  `archive/2026-10-18_superseded/175202/records/`; the tables here are the
  latest and only generation.
- `59` re-draws the figures from these tables; the census numbers are unchanged.

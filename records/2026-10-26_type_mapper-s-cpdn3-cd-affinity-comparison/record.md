# 2026-10-26 — C+D merged s-CPDN3: cosine vs rank-union vs Jaccard clustering

## Question

With s-CPDN3C and s-CPDN3D merged, does clustering on connectivity cosine or
rank-union affinity produce a better Jaccard-connectivity partition than clustering on
Jaccard itself?

## Design

- Fixed for all affinities: the 15% within-class Jaccard tail, A/B/C+D/E classes, 3–5
  subtypes per class, ≥4 neurons per subtype, and the same 24/24/17 removed neurons.
- Candidate affinity: Jaccard, connectivity cosine (bodyId cosine matrix), or
  rank_corr_union. Every candidate partition is scored on **Jaccard**; the only changed
  variable is how the candidates are generated.
- Allocation: max Jaccard size-weighted mean; near-ties within .001 go to higher floor
  coverage.
- Combined pool: for each class and k, take the candidate with the highest Jaccard W among
  the three affinities, then apply the same allocation rule.

## Single-affinity results

| dataset | affinity | k (A/B/C+D/E) | Jaccard weighted | floor | native ARI | native purity |
|---|---|---:|---:|---:|---:|---:|
| MCNS | Jaccard | 19 (5/4/5/5) | **.3418** | 15/19 | .520 | .785 |
| MCNS | cosine | 20 (5/5/5/5) | .3281 | 17/20 | .540 | .793 |
| MCNS | rank-union | 18 (5/4/5/4) | .3243 | 14/18 | .543 | .785 |
| FAFB | Jaccard | 18 (5/4/5/4) | **.3406** | 17/18 | .407 | .684 |
| FAFB | cosine | 19 (5/5/5/4) | .3330 | 18/19 | .348 | .669 |
| FAFB | rank-union | 19 (5/4/5/5) | .3399 | 18/19 | .368 | .669 |
| BANC | Jaccard | 16 (5/3/5/3) | **.1960** | 13/16 | .217 | .619 |
| BANC | cosine | 16 (5/3/5/3) | .1862 | 13/16 | .307 | .660 |
| BANC | rank-union | 16 (5/3/5/3) | .1922 | 13/16 | .307 | .670 |

Jaccard is the best single affinity in every dataset. Cosine alone is lower everywhere;
rank-union is lower but close in FAFB.

## Combined pool

| dataset | k | k_A/k_B/k_C+D/k_E | Jaccard weighted | floor | native ARI | native purity | winning affinities |
|---|---:|---|---:|---:|---:|---:|---|
| MCNS | 19 | 5/4/5/5 | .3418 | 15/19 | .520 | .785 | all Jaccard |
| FAFB | 20 | 5/5/5/5 | **.3449** | 19/20 | .367 | .677 | A/C+D Jaccard; B cosine; E rank-union |
| BANC | 16 | 5/3/5/3 | **.1975** | 13/16 | .255 | .629 | A/C+D Jaccard; B/E cosine |

The pool equals Jaccard in MCNS and improves FAFB (.3406→.3449; k18→k20) and BANC
(.1960→.1975). The gain is modest, but it is obtained without changing the tail, classes,
minimum size or Jaccard objective. The combined scheme is therefore the recommended C+D
result; the Jaccard-only result remains the reference in the 122 report.

## Partition agreement

Jaccard vs cosine / rank-union overall ARI:

| dataset | vs cosine | vs rank-union | combined vs Jaccard |
|---|---:|---:|---:|
| MCNS | .804 | .804 | **1.000** |
| FAFB | .700 | .783 | **.950** |
| BANC | .723 | .673 | **.942** |

The three affinities recover broadly similar partitions (ARI .67–.80), with the largest
differences in C+D and B.

## Stability

Ten spectral seeds per class at the final k give ARI 1.000 in MCNS and FAFB, and in BANC
A/B/E; BANC C+D is the one soft boundary (mean ARI .96, minimum .64). The pooled choice adds
a per-class/k affinity comparison but does not change the tail or the Jaccard objective.

## Outputs

`data/profiling_and_comparison/figures/s_cpdn3_cd_affinity_comparison/`:

- `affinity_comparison.csv` — three single affinities plus the combined pool.
- `affinity_partition_ari.csv` — pairwise ARI between selected partitions.
- `affinity_members.csv` — selected subtype labels for all four schemes.
- `affinity_comparison.png/.svg` — Jaccard score by affinity, per dataset.
- `README.md` — full report.

Earlier exploratory passes are preserved as `run_manifest-20261026_145933.json` (single
affinities), `run_manifest-20261026_150034.json` / `150127` (combined-pool iterations) and
`150201` (pre-stability text). The final combined result is in `run_manifest.json`.

## Gates — all green

- All schemes share the same tail and retained cohort.
- Every final subtype has at least four neurons; every class has 3–5 subtypes.
- The Jaccard row reproduces 122's final scheme.
- The comparison figure is above 50 KB.

## Caveats

- The tail is fixed to Jaccard within-class connectivity for all affinities; a cosine/rank
  tail is a different experiment.
- The combined pool selects a partition per class/k on the target Jaccard score; it is a
  candidate union, not an independent cross-affinity consensus.
- The C+D class remains heterogeneous; the improvement over Jaccard-only is small and
  dataset-dependent.
- Subtypes are dataset-local; no cross-dataset homology claim.
- Full-set first pass, no hemisphere-balanced resampling.

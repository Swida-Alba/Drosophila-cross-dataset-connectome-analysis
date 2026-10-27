# 2026-10-27 — map MCNS to FAFB cd2/d1 subgroups by connectivity

## Question

Map the seven MCNS cd2/d1 subgroups (m1–m7) to the seven FAFB subgroups
(f1–f7) by connectivity similarity.

## Method

`171_cd2_d1_subgroup_mapping.py` uses the existing MCNS×FAFB combined bodyId
similarity matrix
(`manual_groups/data/merged5/MCNS_FAFB_interdataset_bodyid_combined.csv`,
S = (Jaccard + (rank_union + 1)/2 + cosine)/3). It averages S over every
cross-dataset body pair between each MCNS subgroup and each FAFB subgroup,
then reports:

- the 7×7 mean-S matrix and all 49 pair values;
- each MCNS subgroup's row best, runner-up and margin;
- the forced one-to-one assignment maximizing the total (Hungarian);
- bootstrap frequencies over 1,000 resamples of the cells within each
  subgroup (seed 20261027), for both row-best and the forced assignment.

## Result

| MCNS | n | row best | S | forced 1:1 | S | forced freq |
|---|---:|---|---:|---|---:|---:|
| m1 | 4 | f2 | 0.376 | f4 | 0.326 | 0.910 |
| m2 | 4 | f2 | 0.391 | f2 | 0.391 | 0.910 |
| m3 | 6 | f1 | 0.294 | f1 | 0.294 | 1.000 |
| m4 | 4 | f3 | 0.228 | f3 | 0.228 | 1.000 |
| m5 | 4 | f6 | 0.319 | f5 | 0.157 | 0.525 |
| m6 | 4 | f7 | 0.278 | f6 | 0.268 | 0.503 |
| m7 | 2 | f7 | 0.276 | f7 | 0.276 | 0.601 |

Forced assignment sum 1.9407; the next-best assignment (m5→f6, m6→f7,
m7→f5) is 1.9375. Row-best bootstrap frequencies: m1 f2 1.000, m2 f2 1.000,
m3 f1 1.000, m4 f3 0.637, m5 f6 1.000, m6 f7 0.607, m7 f7 0.994.

Heatmap: `figures/cd2_d1_regrouping/subgroup_mapping_7x7.png` /
`.svg`. The matrix is in `subgroup_similarity_7x7.csv`; the detailed table,
long table, bootstrap table and top assignments are under
`manual_groups/data/cd2_d1_regrouping/subgroup_mapping/`.

## Gates — all green

- 28 MCNS and 28 FAFB cells; every bodyId found in the cross matrix.
- Seven non-empty groups per dataset; finite 7×7 matrix.
- Hungarian assignment and 1,000 bootstrap draws complete.
- Heatmap written above 50 KB.

## Caveats

- The forced 1:1 map is a mathematical optimum, not seven homologous pairs.
  m5→f5 is a compromise (row best f6, 0.319 vs 0.157); f5 has no strong MCNS
  partner (maximum 0.157).
- m1→f4 is also a compromise (row best f2, 0.376 vs 0.326); m2 takes f2 in
  the forced map because the total is higher.
- m4's row best (f3) is only 0.637 in bootstrap and f2/f4 are close; m6 splits
  f6/f7 (0.393/0.607). Treat these as tentative.
- The matrix is bodyId-level cross-dataset S; it is not a new profile
  computation and does not change the subgroup annotations.

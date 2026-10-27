# 2026-10-27 — per-neuron s-CPDN3 category validation

## Question

For every s-CPDN3 neuron, compare its connectivity similarity with all
s-CPDN3 subgroups and identify neurons whose current category may be wrong.

## Method

`183_validate_scpdn3_categories.py` uses each dataset's all-clock combined
bodyId matrix (S = (Jaccard + (rank_union + 1)/2 + cosine)/3). For every
profiled s-CPDN3 neuron it computes the mean S to every s-CPDN3 subgroup,
excluding the neuron itself from its own subgroup. MCNS/FAFB use the current
working cd2/d3/d1 names; BANC uses its canonical 12 groups (no d3; BANC d2 is
a singleton and is not scored).

A second check uses the top-10 nearest neighbours (self excluded):
`switch-supported` requires the best other group to exceed the assigned group
and be the top-10 majority with assigned support <0.5. `switch-mean-only`
means the group mean favours another group but the neighbour vote does not.
`borderline` means the assigned group wins by <0.01.

## Result

| dataset | scored | margin<0 | switch-supported | mean-only | borderline |
|---|---:|---:|---:|---:|---:|
| MCNS | 159 | 10 (6.3%) | 3 | 7 | 1 |
| FAFB | 157 | 13 (8.3%) | 9 | 4 | 2 |
| BANC | 113 | 36 (31.9%) | 13 | 23 | 4 |

BANC has one unscored singleton (s-CPDN3d2, 1 profiled cell).

Strongest switch-supported outliers:

| dataset | bodyId | assigned | best other | margin | top-10 assigned |
|---|---|---|---:|---:|---:|
| BANC | 720575941473335616 | e1 | a1 | -0.2561 | 0.0 |
| BANC | 720575941478137962 | cd1 | a1 | -0.2005 | 0.0 |
| BANC | 720575941552600575 | cd1 | d1 | -0.1923 | 0.0 |
| BANC | 720575941601795369 | d1 | cd2 | -0.1676 | 0.0 |
| FAFB | 720575940610128082 | a1 | ab1 | -0.1624 | 0.2 |
| FAFB | 720575940627299940 | c1 | cd2 | -0.1587 | 0.3 |
| FAFB | 720575940629548764 | c1 | cd2 | -0.1442 | 0.4 |
| FAFB | 720575940630152076 | cd1 | d3 | -0.1368 | 0.4 |
| MCNS | 58554 | cd1 | d3 | -0.1318 | 0.4 |
| BANC | 720575941590925964 | e2 | e1 | -0.1164 | 0.1 |

Systematic boundaries:

- FAFB c1 → cd2: 4 of 16 c1 cells supported.
- FAFB a1 → ab1: 2 (and 3 more mean-only).
- FAFB cd1 → d3: 1; FAFB e2 → e1: 1; FAFB a2 → d2: 1.
- MCNS cd1 → d3: 1; MCNS e2 → e1: 1; MCNS d3 → cd2: 1 (the SMP222 bridge cell
  75568).
- BANC: cd1 is the least stable group (7/11 negative, 4 supported); a1 has
  2 supported moves to cd2, cd1 has 2 to a1, and e1 has one strong move to a1.

## Files

- `sCPDN3_validation/neuron_validation.csv` — all scored neurons.
- `outliers.csv` — all non-ok rows; `outliers_supported.csv` — the 25
  switch-supported rows.
- `group_summary.csv`, `dataset_summary.csv`.
- Figures: `sCPDN3_validation_margins`, `sCPDN3_validation_assigned_vs_best`,
  `sCPDN3_validation_outliers`.

## Gates — all green

- 429 neurons scored (159 + 157 + 113); BANC d2 singleton excluded.
- Every scored neuron has an assigned group with ≥2 profiled cells.
- Top-10 neighbour votes and margin/rank computed for all.
- Outlier figures written.

## Caveats

- A negative margin is evidence of a weak boundary, not proof of a wrong
  annotation; `switch-supported` is the stronger subset.
- Group-mean similarity is sensitive to group size; the top-10 neighbour vote
  is reported to counter that.
- BANC labels are coarser (cd2/d1 not refined) and connectivity-inferred;
  its 31.9% negative rate should not be compared directly with MCNS/FAFB.
- The validation uses within-dataset connectivity only. A cross-dataset check
  is a separate analysis.

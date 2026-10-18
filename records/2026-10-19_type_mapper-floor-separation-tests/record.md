# 71 — APDN3 / s-CPDN3A-E separation tests stored and scattered against the floor

**Date**: 2026-10-19 02:18 → 02:23 · **Script**:
`analysis/71_floor_separation_tests.py` ·
**DROCAT**: `6e1b88750ef877cfa1df6f855f9a31f1940d67e5` on `v4.5.0`,
**`drocat_dirty: false`** (no DROCAT module is on the analysis path) ·
**Grade**: **quotable** (deterministic grid; inputs hash-pinned).

## Question

The APDN3 and s-CPDN3A-E groups were tested against the non-DN3 floor — the
lowest primary (`jaccard overall`) within-type mean among the non-DN3 clock
types. Which tested separations clear it, and which do not? Store the tests as
one data table and draw the minimum within-group jaccard against the number of
groups, with the floor marked.

## Floor

The census's non-DN3 minimum is **DN2** in every volume:

| volume | DN2 within | n | within pairs |
| --- | ---: | ---: | ---: |
| male-cns:v1.0 | 0.2655 | 4 | 6 |
| flywire_FAFB_v783 | 0.2586 | 3 | 3 |
| banc_v888 | 0.1356 | 3 | 3 |

The small sample matters: DN2's within mean rests on 3–6 pairs, so its point
estimate is a wide interval, not a tight floor. It is nevertheless the
declared benchmark for this test.

## Method

- Inputs: the direct APDN3 and s-CPDN3A-E runs' `jaccard overall`,
  `rank_union overall` and morphology `vector_v2` bodyId matrices, aligned on
  the common bodyIds.
- Affinities: jaccard is used directly (already [0, 1]); `rank_union` and
  `vector_v2` are shifted with `(s + 1) / 2` before mixing.
- Methods: jaccard-only, morphology-only, rank-union+morphology, and
  jaccard+morphology at 50/50, 70/30 and 85/15. Spectral clustering with a
  precomputed affinity, k-means labeling, seed 0 and `n_init=50`.
- Grid: k=2…6 for APDN3, k=2…20 for s-CPDN3A-E, every group at least two
  neurons. The metric is the **minimum** within-group `jaccard overall`.
- Supplementary tests: the five settled s-CPDN3A-E subtypes, the analysis-70
  groups restricted to B/C/D and extended to A/E, a recursive
  rank-union+morphology split, and pair-matching fragmentation.

## Findings

- **APDN3 clears the floor.** Jaccard-only k=2 gives the stable 4/8 split with
  minima **0.2866 / 0.2622 / 0.1858** (MCNS/FAFB/BANC) against floors
  0.2655 / 0.2586 / 0.1356. The 70/30 jaccard+morphology k=3 gives 4/4/4 on
  MCNS and FAFB and 4/6/2 on BANC, minima **0.3108 / 0.2701 / 0.2330**. The
  jaccard-bearing methods pass at k=2/3; morphology-only fails on MCNS k=2
  (0.2273) and FAFB k=2/3/5 (0.1716 / 0.1542 / 0.2582), and 50/50 fails FAFB
  k=2 (0.2163) but passes at k=3 (0.2701).
- **s-CPDN3A-E never clears the floor at k≤20.** Best minima:
  jaccard **0.2284 / 0.2493 / 0.0853**, jaccard+morphology 70/30
  **0.2353 / 0.2493 / 0.0726**, rank-union+morphology
  **0.2275 / 0.2401 / 0.0932**, morphology-only
  **0.1422 / 0.1230 / 0.0651**, settled five subtypes
  **0.1516 / 0.1476 / 0.0824**. Every method misses every volume floor.
- **Fragmentation is the only A-E route.** A maximum matching of pairs above
  the floor finds **79 / 77 / 54 pairs** covering 158 / 157 / 108 neurons,
  with minimum pair values 0.2679 / 0.2609 / 0.1364; the leftovers are
  singletons. That is a fragmentation, not a type partition. The recursive
  rank-union+morphology split produces 22 / 43 / 20 groups and still bottoms
  out at 0.0429 / 0.0213 / 0.0000.
- The scatter makes the separation obvious: APDN3's points sit above the
  dashed floor at k=2–3; the A-E points remain below it across the whole
  k≤20 sweep, and morphology-only is the lowest series.

## Deliverables

`data/profiling_and_comparison/standalone_type_comparisons/floor_separation_tests/`

- `tables/floor_definition.csv` — DN2 floor, n and pair count per volume;
- `tables/non_dn3_within.csv` — every non-DN3 type's within mean;
- `tables/floor_tests.csv` — **402** grid rows (group × volume × method × k)
  with sizes, minimum, median and weighted within, floor and pass flag;
- `tables/supplementary_tests.csv` — **12** rows for the 70 groups, recursive
  split and pair matching;
- `tables/recommended_members.csv`, `tables/split_summary.csv` — **30** rows
  with the APDN3 2-way and 3-way memberships and the A-E settled subtypes;
- `figures/floor_scatter.png` — the six-panel scatter (**559 KB**);
- `report.html` + `README.md` + `open_report_in_chrome.command`.

## Gates — all green (5)

The census's non-DN3 minimum is DN2 in every volume; every grid partition has
no group under two neurons; the APDN3 jaccard 2-way split passes the floor in
all three volumes; the grid, supplementary, membership and summary tables are
present; the scatter is above the 50 KB floor and the report embeds it.

## Decisions

- **Jaccard is used directly** as an affinity; only the signed scores are
  shifted. This matters: the earlier 70-pipeline/jaccard-mixture runs used
  `(1+jaccard)/2`, which changes the spectral graph and produced a different
  APDN3 k=2 partition. The stored grid is the corrected comparison.
- The grid keeps the minimum within-group value as the criterion, not the
  weighted mean: a separation is only useful if **every** subgroup clears the
  floor.
- The supplementary tests are stored but not plotted in the k≤20 sweep
  because fragmentation has k≈60–80 and the recursive split has k=22–43;
  plotting them on the same axis would compress the comparable grid.
- The analysis reads committed matrices; no DROCAT module runs on the path.

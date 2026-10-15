# 60 — revision-5 type-level homolog pass: the run the author asked for, and what it found

**Date:** 2026-10-15 → 2026-10-16 (the pass spans midnight; one folder holds it, the pause
narrative is kept as `record-2026-10-15_paused.md` and `HANDOFF_resume_2026-10-15.md`).
**Script:** `analysis/60_clock_similar_candidates.py` — `homologs` → `visualize` →
`morphvalues` → `report`.
**Plan:** revision 5, §16 of `todo-list/plan-2026-10-14-clock-similar-candidates.md`.
**Datasets:** `flywire_FAFB_v783`, `male-cns:v1.0`.
**Backend:** DROCAT `2b892f9d`, **dirty** → working evidence, not quotable (AGENTS.md §5).

## Question

One Connectivity **Find Homolog** run per clock type at the UI's own defaults, that run's own
embedded **top-6-candidate-type** visualization, then production vector_v2 similarity
**values only** for the neurons those scenes rendered — no null sample, no baseline, no
verdict — with the relabeled male-CNS neurons handled through the 21 settled types.

## What ran

| Stage | Result |
|---|---|
| `homologs` | **42/42 groups searched** (FAFB 21 by type name; male-CNS 21 as their wholly-inside native names + exact bodyIds for the three straddling types). **36,787 pair rows**, **5,108 distinct candidate cells**, sort monotonicity in `jaccard` verified on all 46 queried keys, 16,037 rows from FAFB and 20,550 from male-CNS. |
| `visualize` | 461 rendered type rows → **1,559 candidate cells**, 1,947 per-type slots under a cap of 10 (backend member cap is 20), **45,969 pairs queued**. The cohort is the backend's own `visualized`/`visualization_rank` selection, attributed to settled groups through the *call's source cells*, never through a type's spelling. |
| `morphvalues` | **45,091 / 45,969 pairs carry a vector_v2 value** (98.1%). FAFB **42,787/42,787 = 100%**; male-CNS **2,304/3,182 = 72%**, the 878 misses all `target_not_in_local_morphology_cache` (144 outsider cells with no local skeleton or vector — a named coverage gap, not a zero). Values: mean 0.297, median 0.238, p10 −0.16, p90 0.55, max 1.0. |
| `report` | Study README + `summary_by_group` (**30 rows** = 21 FAFB + 9 male-CNS groups; **12 of 21 male-CNS groups produced no scored pair at all**, all of them because their cohorts' targets have no local morphology material) + `outsider_type_rollup` (207 rows: 162 FAFB, 45 male-CNS). |

## Answer — the outsider types the clock groups keep reaching

Measured on 21,571 scored pairs against **1,050 distinct cells outside the settled clock
rosters** (median value 0.130, p90 0.453, p99 0.695 — i.e. most outsiders are morphologically
unlike the clock cells they were reached from, which is what makes the high tail interesting):

| Dataset | Candidate type | Clock groups reaching it | Cells | Mean vector_v2 | Max |
|---|---|---|---|---|---|
| FAFB | `SMP523` | **7** | 8 | 0.170 | 0.855 |
| FAFB | `aMe8` | 6 | 4 | 0.128 | 0.591 |
| FAFB | `SMP346` | 6 | 4 | 0.104 | 0.674 |
| FAFB | `SMP517` | 5 | 9 | 0.250 | 0.729 |
| FAFB | `SMP335` | 5 | 2 | 0.130 | 0.767 |
| FAFB | `CB0386` | 4 | 2 | **0.404** | 0.846 |
| FAFB | `CB3054` | 4 | 8 | 0.348 | 0.875 |
| FAFB | `CB3501` | 4 | 3 | 0.223 | 0.630 |
| FAFB | `CB1059` | 4 | 3 | 0.212 | 0.683 |
| FAFB | `SLP364` | 4 | 4 | 0.209 | 0.589 |

Per-group means run 0.34–0.47 at the top (FAFB DN1pA 0.425 over 48 cells; male-CNS DN1pA 0.467
over 30) and the deeply-sampled s-CPDN3 families sit at 0.34–0.37 over hundreds of cells. Every
male-CNS top group's `top_type_by_mean` is the group itself; the outsider signal there is
confined to the rows named above.

**Read with support, not by mean alone.** The highest means of all belong to single-group,
8-pair readings (`aMe23` 0.695, `DN1-l` 0.527, `SLP184` 0.504) and are too thin to lean on.
Among types reached by **at least three clock groups** the leaders are `CB0386`
(4 groups, mean 0.404 over 204 pairs, max 0.846), `CB3054` (4 groups, 0.348 over **812**
pairs — the best-supported high reading), `CB3751` (3 groups, 0.327) and `SMP517`
(5 groups, 0.250 over 983 pairs). By breadth alone `SMP523` leads: 7 of 21 clock groups
reach it. Nothing here is a qualification — a value is a measured resemblance, and the
pass drew no null, no bar and no verdict.

## The measurements that shaped the run

- **Exact-bodyId queries cost ~134 s per cell** (APDN3's 12 cells: 1,604 s) while a type-name
  group costs ~135–600 s whatever its size — ~8.8 h projected vs ~1.5 h measured for the
  male-CNS half after the per-group planner (§16.2 revision).
- **All 42 male-CNS native types resolve dataset-wide to exactly their roster cells**, and
  only three straddle two settled labels — so names are the cheap *sound* route and the
  straddles carry only 30 of 245 cells as ids.
- **`LNd_CRY+`/`LNd_CRY-` shared one folder name** until a uniqueness pass over the 21 labels
  fixed it; the pair was re-searched (6 min) and no other folder's name changed.
- Two driver defects the first downstream pass exposed and this record's reruns fixed: the
  cohort filter consumed itself inside its per-type loop (461 ranked types → 0 cells), and the
  MCNS cohort was keyed by native names instead of settled groups.

## Deliverables

- `data/profiling_and_comparison/clock_similar_candidates/` — `README.md`, `manifests/`
  (`homologs_manifest_*`, `visualize_manifest`, `morphvalues_manifest`, `report_manifest`,
  `run_registry`), `tables/` (Parquet + committable CSV views) and the backend's own exports
  and rendered scenes under `backend_runs/`.
- This record; `provenance.json`; the pause history beside it.

## Not claimed

No qualified candidate census, no false-discovery reading, no Figure 3 evidence, no NBLAST
comparison. The §9.2 cohort machinery (background cohort, null ledger, qualification, folds)
was not run — revision 5 deliberately replaced it — and `nominate`/`prepare`/`vector`/
`calibrate`/`sensitivity` still exit with that reason. The 878 unscored male-CNS pairs are a
material gap: any statement about male-CNS outsiders is conditional on the 144 cells that
have local morphology material.

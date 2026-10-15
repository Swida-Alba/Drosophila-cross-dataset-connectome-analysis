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
| `homologs` | **42/42 groups searched** (FAFB 21 by type name; male-CNS 21 as their wholly-inside native names plus exact bodyIds for the three straddling types), **36,787 pair rows**, 5,108 distinct candidate cells, sort monotonicity in `jaccard` verified on every group. |
| `visualize` | The backend's own per-query rendering markers selected **19,152 pair rows → 2,019 candidate cells** (1,097 FAFB, 922 male-CNS across all 21 groups each), 3,169 capped slots, **80,088 pairs queued**. |
| `morphvalues` | **80,088 / 80,088 pairs carry a vector_v2 value — 100% on both volumes.** 212 missing male-CNS target skeletons were fetched through the NeuPrint API and persisted into the cache the scorer reads (141 + 71 in two rounds). |
| `report` | Study README + `summary_by_group` (42 rows = **21 FAFB + 21 male-CNS**) + `outsider_type_rollup` (292 rows: 162 FAFB, 130 male-CNS). |

**Acquisition is the part that was missing, not the scoring.** `score_pairs` reads local
material only, so an outsider cell without a cached skeleton returns no value; the
visualization has always fetched that material through DROCAT's own acquisition, and the
scoring stage now does the same — it scores, finds the targets that came back empty, fetches
exactly those and re-scores. Nothing is fetched speculatively, which is why FAFB (served by
the local release bundle) costs no network calls at all.

## Answer — the outsider types the clock groups keep reaching

Measured on **48,894 scored pairs against 1,532 distinct cells outside the settled clock
rosters** (855 FAFB, 677 male-CNS; median value 0.099, p90 0.414, p99 0.660 — most
reached outsiders are morphologically unlike the clock cells that reached them, which is
what makes the high tail the interesting part):

| Dataset | Candidate type | Clock groups reaching it | Cells | Pairs | Mean | Max |
|---|---|---|---|---|---|---|
| FAFB | `SMP523` | **7** | 8 | 825 | 0.170 | 0.855 |
| FAFB | `aMe8` | 6 | 4 | 242 | 0.128 | 0.591 |
| FAFB | `SMP346` | 6 | 4 | 388 | 0.104 | 0.674 |
| FAFB | `SMP517` | 5 | 9 | 983 | 0.250 | 0.729 |
| male-CNS | `SMP523` | 5 | 8 | 525 | 0.239 | — |
| FAFB | `CB0386` | 4 | 2 | 204 | **0.404** | 0.846 |
| male-CNS | `CB0386` | 3 | 2 | 198 | 0.305 | 0.679 |
| FAFB | `CB3054` | 4 | 8 | 812 | 0.348 | 0.875 |
| male-CNS | `SLP337` | 4 | 6 | 302 | 0.335 | 0.762 |

**`CB0386` is the one that reproduces across volumes** — it is among the best-supported
outsiders in FAFB (4 groups, mean 0.404) *and* in male-CNS (3 groups, mean 0.305), which is
the only finding here that two independent connectomes agree on. `SMP523` is the breadth
leader in both (7 and 5 groups). The cautionary case is male-CNS `CB1008`: reached by 5
groups over 1,147 pairs with a mean of −0.001, i.e. broad connectivity reach and no
morphological support at all.

Per-group leaders (highest single outsider value per group) put the s-CPDN3 family and the
DN1p* group at the top: `SMP540` 0.901 for FAFB s-CPDN3C, `SMP514` 0.881 for LPN,
`CB3054` 0.875 for s-CPDN3E, `SMP523` 0.855 for DN2, `CB0386` 0.846/0.820 for s-CPDN3D/A.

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
  group costs ~135–600 s whatever its size — ~8.8 h projected against ~1.5 h measured for the
  male-CNS half after the per-group planner.
- **All 42 male-CNS native types resolve dataset-wide to exactly their roster cells**, and only
  three straddle two settled labels, so names are the cheap *and* sound route; the straddles
  carry 30 of 245 cells as ids.
- **Four defects that only running exposed**, each fixed and re-measured: the cohort filter
  emptied itself per type (461 ranked types → 0 cells); a folder-level query key collapsed a
  mixed male-CNS group onto one settled label (12 of 21 groups had no cohort); the rendering
  markers live only in the nested per-query summaries, not the folder-level one (9 → 19 → 21
  groups as each was fixed); and `LNd_CRY+`/`LNd_CRY-` shared one folder name. Profile cost
  4.4 ms/neuron (FAFB) and 62.3 ms/neuron (male-CNS, one-time index build); peak RSS ≈ 12 GB.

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

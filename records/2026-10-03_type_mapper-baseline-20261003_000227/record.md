# Cell 0 of the 2×2: both targets exported in full-map, on the grid's launch head

**Date** 2026-10-03 · **Script** `analysis/01_type_mapping_clock_baseline.py --scope full`
→ exports stamped `20261003_000227` · **Provenance** DROCAT `dc24a1d`, `drocat_dirty: true`
(the 5-entry `TypeLevelRefill` set; none of the 48 modules `01` imports is among them — measured
yesterday on the same feature and re-checked as part of launching the grid)

## Why it exists

`_plan/plan-tmvev-family-curated-banc-full-mcns.md` names this cell 0: the grid validates
`FAFB → banc_v888` and `FAFB → male-cns:v1.0` in **both** route scopes, but only male-CNS had ever
been exported in `full`. A validation cell has to dock against a versioned mapping-side export of the
same scope, so BANC's full-map table had to exist before `06` could be asked to hold it beside the
curated one.

## The figures, and what full-map costs BANC

| target | scope | pairs | claimed flows | claim set (target) | claim set (source) | pool union over flows | pool universe in the table | reached by >1 FAFB type |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `banc_v888` | curated (re-baselined 10-02) | 42 | 39 | **198** | 223 | 205 | 207 | **0** |
| `banc_v888` | **full** | 54 | 51 | **205** | 227 | 211 | **221** | **19** |
| `male-cns:v1.0` | curated | 43 | 43 | 204 | 212 | 204 | 219 | 10 |
| `male-cns:v1.0` | **full** | 51 | 51 | **230** | 211 | 230 | — | — |

Three readings, each with its basis named (§9):

1. **Full-map widens BANC modestly where it widens male-CNS a lot**: BANC claims +7 neurons
   (198 → 205) and 14 more pool neurons (207 → 221); male-CNS claims **+26** (204 → 230). If the grid
   shows the same pattern at bodyId level, the scope question is mostly a male-CNS question.
2. **Full-map brings BANC's ambiguity back.** Curated today has **0** neurons reached by more than one
   FAFB clock type — the re-baselining retired the 23 — while full-map reaches **19**. The transitive
   licensing that fills coverage also re-admits rival pools, so "BANC has no mapping ambiguity" is a
   statement *about the curated scope*, not about the mapper in general. That is exactly the sentence
   the grid has to be read with.
3. **Cross-head stability, measured rather than assumed.** Male-CNS full reproduced yesterday's run
   exactly — 51 flows, 51 claimed, 230 target claims, 211 source, 230 pool — on a different head
   (`8dcba41` → `dc24a1d`). Same scope, same figures: the mapper's full-map answer is not drifting
   under the sibling sessions' work, which is what makes it worth spending six hours validating.

## In git

Force-added: `data/raw/type_mapping/FAFB-to-BANC/type_mapper_results/mapping_flywire_FAFB_v783_banc_v888_full_20261003_000227.csv`
— the first versioned BANC full-map table. The male-CNS full export of the same scope from 10-02
(`…_full_20261002_222343.csv`, already tracked) is **not** duplicated here: its content is identical
(reading 3 above is the check), only its embedded `exported_at`/`git_rev` differ, and versioning a
second copy of the same measurement is how two "sources" start disagreeing later.

## Running now

The grid itself launched at 00:03 on this head under `analysis/20_run_tmvev_grid2x2.sh` (pid
recorded in the queue dir), queued behind the other session's test run by its own pre-flight so no
cell starts while the tree is being edited. Each cell logs its `git_head` and dirty count into
`grid_summary.tsv`; if the head moves mid-queue the runner says so out loud, because a matrix spanned
across heads is the 09-27 failure this repo already paid for once.

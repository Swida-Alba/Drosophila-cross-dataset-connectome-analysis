# 8. Reproducibility state of each artifact

Moved verbatim from `AGENTS.md` section "8. Reproducibility state of each artifact" on 2026-10-11 so that `AGENTS.md`
stays under the project-doc byte budget (see `document-size-budget.md` here). Every line below is
unchanged from that section; only this header was added.

---

## 8. Reproducibility state of each artifact

| Artifact | DROCAT commit at its own run | Quotable? |
| --- | --- | --- |
| 01 mapping exports + 03 claim sets (242/204/198) | `8bd99e6`, **dirty** | no — re-run 01→03 after DROCAT commits |
| 04's 63 profile renders (stamp `full4`) | `85ceaf0`, **dirty** | no — this is the binding one: 05/07/08 all compose these pixels |
| 05 plate, deck page 1 | `f8c2005` clean compose over dirty renders | no — a clean flag on the compose does not certify the pixels |
| 07 population page (deck page 2) | `dcee2fb`, **dirty** | no |
| 08 BANC set-comparison page (deck page 3) | `6ea9952`/`8bd99e6`, **dirty** | no — but its membership table is byte-identical when rebuilt from the 09-28 export |
| 06 TM VEV ingest, **8 cells** (09-28) | every cell `8bd99e6`, **dirty** — but one tree, and the dirty set was verified at launch to be 10 files of `docs/` + `vispath`, none on the TM VEV import path | no — §5 does not grade *which* files are dirty; re-run 01→08 + 06 after the next DROCAT commit if a quotable matrix is needed |
| 06 TM VEV ingest, **MCNS→FAFB `family`** (09-29) | `7e51c97`, **dirty** — dirty set verified at launch to be 5 UI files, none reachable from the TM VEV import path (measured by module load, not by reading the diff) | no — but its 107/242 round-trip reading is reproducible from the docked run folder, and the folder is the only copy once DROCAT's `local_data/` is cleared |
| **`54` connectivity comparison, both lanes** (`data/profiling_and_comparison/profiling_…_20261013_{133143,135537}/`) | `78ffc8e`, **clean** (`drocat_dirty: false`, 0 dirty entries) | **yes** — the first quotable generation of this folder; the two lanes were certified 23 minutes apart on that one commit and are byte-identical at both granularities. The four earlier generations (10-10, 10-11 ×2, 10-12 ×2) were all dirty and are archived |
| **`55` morphology comparison** (`morphology_comparison_*_20261013_1356{17,19,20}/`, `morph_cross_…_20261013_135622/`) | `78ffc8e`, **clean** | **yes for the scores and matrices** — every `morph_v2` score is byte-identical to the dirty 10-11 pass, which proves that pass's read path was the committed one. **No for a cross-dataset null bar**: `null_p95` samples a universe narrowed to locally cached skeletons (`morph_cross_dataset.py:369-377`), so it moves between dates on the same commit; cite scores, never bars |
| **`58` per-type cohesion tables** (`data/profiling_and_comparison/similarity_statistics/tables/`, 57 cells x 21 types) | `78ffc8e`, **clean** (it reads the folders above, both morphology methods) | **yes** — deterministic given `--perm`/`--seed` (one seeded stream per cell, so a p never depends on iteration order); the permutation floor `1/(P+1)` is published beside every p, Every type is tested by TWO statistics on the same permutations — `delta` (intra vs the type's own cross-type pairs, on the metric's own scale) and `auc_vs_whole_matrix` (scale-free rank against the whole matrix) — and needs both at q ≤ 0.05, because the metrics' realized distributions are incommensurable (`metric_audit.csv`); and every test is published again against the population baseline (`comparator_swap_by_cell.csv`). Its rank_corr cells carry a DROCAT-side caveat, not a dirty-tree one: `profile_comparator.py:12707` re-scores pairs in list order, so the backend's `type_avg` rank_corr diagonal is not a fold of its own matrix (bounded, measured ≤ 0.1388) |
| **`59` cohesion figures** (`data/profiling_and_comparison/similarity_statistics/figures/`) | `78ffc8e`, **clean** (no DROCAT code on the path — it reads `58`'s CSV) | **yes** — the figure's own gates recompute every verdict from its q pair and delta before drawing (a table whose verdict contradicts its own statistics is refused), and the PNGs were inspected as pixels (two layout faults survived all five gates) |

`drocat_dirty: true` means the modules that produced the artifact were uncommitted at
the time, which is exactly the state §5 refuses to publish. Two traps measured on
2026-09-27/28: **a compose-only re-run can flip the flag to false without earning it**
(the deck reads clean while the renders underneath it do not), and **a queue that runs
against the live worktree is a sequence of trees**, so read provenance per run — DROCAT's
head moved five times in one day (`f8c2005 → dcee2fb → e0b148b → a63a9ab → 8bd99e6`)
while a sibling session edited the mapper, the morphology engine and TM VEV.

The second trap is avoidable and was: launching the matrix *after* the commits landed
made all eight cells record `8bd99e6`, and that alone resolved the 09-27 ladder FAIL —
BANC's run null bar and backdrop sample (n=1054) are identical across the three graded
modes on one tree, where they moved on the shifting one. So a cross-cell invariant FAIL
on a dirty queue is evidence about the queue before it is evidence about the code; re-run
on a stable head before filing it as a defect. What survived the clean re-run is a real
defect: the top-N window cut is positional rather than chain-ordered, so a perfect tie
block at the boundary can swap members between modes (the 09-28 record's single auditor
FAIL).

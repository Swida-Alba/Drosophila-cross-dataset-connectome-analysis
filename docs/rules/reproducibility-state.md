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
| **`54` connectivity comparison** (`data/profiling_and_comparison/profiling_…_20261018_170625/`, custom lane; the tier-0 witness `…_170631/` was retired to `archive/2026-10-18_tier0-lane-retired/`) | `d563b94`, **clean** (`drocat_dirty: false`, 0 dirty entries; run from a clean worktree with the shared caches symlinked) | **yes** — the custom lane is the live article lane. The retired tier-0 witness formed 21/21 anchors and is 151/153 core files byte-identical to the custom lane at both granularities; its 153-file core is hardlinked to the custom lane in the archive, so its manifest hashes still resolve. Against the 2026-10-13 generation 121/153 are byte-identical; the 30 that move are all BANC intra label matrices + cross label matrices (max |Δ| 0.015 / 0.023) from `5b0ce822` mixed-type partner fold (`partner_fold_mixed`: `CB1215`, `CB2438`, `CB2901`), not a lane or cache artifact |
| **`55` morphology comparison** (`morphology_comparison_MCNS_FAFB_BANCv888_…_20261018_170756/`, ONE suite folder) | scoring pass `d563b94`, **clean**; label-level/matched-overview contract update `2d6cac2`, **clean** | **yes** — the one-folder suite (intra per volume with both methods + six cross pairs) reproduces the seven-folder 2026-10-13 generation: vector_v2 intra matrices byte-identical; FAFB/BANC NBLAST byte-identical (MCNS NBLAST max |Δ| 9.7e-4, numeric); cross matrices/scores/null bars equal to machine precision. The cross **type-level comparison now carries the LabelMapper labels** (`morph_labeltype_matrix.csv`) and the **inter-dataset comparison is matched-label only** (`overview.csv` / `morph_matched_label.csv`, 21 labels × 6 pairs; same label in source and target), rebuilt from the saved scores without re-scoring on `2d6cac2`; the native type matrix is a diagnostic. A cross-dataset null bar is still never citable across dates |
| **`58` per-type cohesion tables** (`data/profiling_and_comparison/similarity_statistics/tables/`, 57 cells x 21 types) | `d563b94`, **clean** | **yes** — 1,197 rows, 1,093 cohesive / 85 not-significant / 19 intra-not-above-inter (25 of 57 cells), reproducing the 2026-10-13 census cell for cell; six tables sha-pinned in `statistics_manifest.json`. The BANC label movement and MCNS NBLAST noise do not change a verdict |
| **`59` cohesion figures** (`data/profiling_and_comparison/similarity_statistics/figures/`) | `d563b94`, **clean** (no DROCAT code on the path — it reads `58`'s CSV) | **yes** — same 1,197-row input (sha `1c3530fd…`), four pages re-drawn, 11 gates recompute every verdict from its own q pair and delta before drawing; PNG sha256s in `figure_manifest.json` |
| **`68` standalone direct comparisons** (`data/profiling_and_comparison/standalone_type_comparisons/`, six run folders) | `b2f3ef0d`, **clean** (`drocat_dirty: false`, run from a clean worktree with the shared caches symlinked) | **yes** — fresh runs of the 54-style connectivity lane (tier-0 label overlay, partner grouping, bodyId level, profile cache bypassed so every profile is rebuilt from the connection caches) and the 55-style morphology suite (both methods, group-only custom presets, `53`'s full map for the matched-label cross), all three volumes; six reports + hub; 7 gates. Values reproduce the 21-type generation's group submatrices: APDN3 connectivity within 0.1952 / 0.2021 / 0.1461 (MCNS/FAFB/BANC), s-CPDN3A-E 0.0824–0.2354, s-CPDN3B/C/D 0.0875–0.1917. BANC's zero-connection member is absent from the connectivity bodyId matrices (114/69 axes) after DROCAT `b2f3ef0d`, whose regression test pins the small- and large-batch paths; morphology keeps it (115/70). The earlier extraction is archived under `archive/2026-10-18_superseded/extracted-standalone/` |
| **`70` s-CPDN3B/C/D three-group regrouping** (`data/profiling_and_comparison/standalone_type_comparisons/s-CPDN3B_C_D_regrouping/`) | `454454e3`, **clean** (`drocat_dirty: false`) | **yes** — three deterministic spectral partitions per volume (connectivity `rank_corr_union overall`, morphology `vector_v2`, and the equal-weight joint affinity), seed-stable at ARI 1.000 across 20 seeds; the joint groups are rendered as three Skeleton-backend scenes with `layer_map_csv`. The partitions are near-independent across modalities (ARI 0.089 / 0.018 / 0.133) and the joint follows morphology (0.503 / 0.753 / 0.587); the settled B/C/D labels are not recovered (ARI 0.243 / 0.147 / 0.098). k=3 is the requested cut, not a silhouette optimum (k=2…6 sweep published). BANC's connectionless neuron is excluded from all three partitions. |
| **`71` hemisphere-balanced floor tests** (`data/profiling_and_comparison/standalone_type_comparisons/floor_separation_tests/`) | `0a8eb37b`, **clean** (no DROCAT module on the path) | **yes** — four scores only (jaccard, vector_v2, NBLAST, rank_union), 10 hemisphere-equal draws per group/volume, k=2–30 (APDN3 caps at 6). APDN3 jaccard/rank_union k=2 (4/8) clears the DN2 floor (0.2866 / 0.2622 / 0.1858); s-CPDN3A-E never clears at k≤30 (best 0.2421 / 0.2493 / 0.0947; NBLAST and vector_v2 lower). Only pair-matching fragmentation reaches it. 338 aggregate rows and 3,090 raw draws are hash-pinned; the six-panel scatter is stored as PNG and a PPT-safe editable SVG. |
| **Connectivity report refresh (54 + 68, 2026-10-19)** (`data/profiling_and_comparison/profiling_…_170625/` and the three `standalone_type_comparisons/connectivity/*/profiling_*` report sets) | `d0114cd7`, **clean** (report-only from a clean worktree) | **yes** — no score/CSV touched; each report has the inline Plotly bundle (no external `plotly.min.js`), three cards per panel (jaccard/cosine/rank_union, one column), 9 hub cards and 27 per-dataset cards (APDN3 18: no type level). Verified alone via `file://` in Chrome with no console messages. Old reports and hidden metric heatmaps archived. |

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

The 2026-10-13 rows of `54`/`55`/`58`/`59` above were superseded on 2026-10-18 and their artifacts archived under `archive/2026-10-18_superseded/175202/` (data folders as `git mv` renames, records beside them); the rows now describe the 2026-10-18 generation.

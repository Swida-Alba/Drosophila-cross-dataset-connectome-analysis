# 122 — 1 % sparse-module retry, 32-type mirror  (2026-10-31)

**Question.** The 3 % exact type-level shared output was sparse; which sparse modules become visible at a 1 % gate, and which still need per-dataset diagnostics?

**Population.** The 32-type clock map (242 FAFB / 245 MCNS / 197 BANC). The 1 % sparse group scope was rediscovered with `103 --threshold 0.01` for 32 targets; the type productions then inherited it.

**Rule.** The per-module threshold table applies 1 % to the sparse input modules (`sensory_ascending`, the nine `secretory_*`) and to the output amines, `other_peptidergic`, `secretory_*` minus CAPA and the seven descending families. Dense modules stay at 3 % in the `../3pct/` generation; visceral stays MCNS-only at 2 %. No new discovery: the sparse productions inherit the group scope already materialized in their roots. 1 % page = top-3 per `(source type, target type)` pair; 5 % page = all accepted shared paths above 5 %.

**Productions (1 %).** FAFB input: 75,090 paths, 297/448 pairs; MCNS input: 50,245 paths, 461/896 pairs; BANC input: 53,118 paths, 315/864 pairs; FAFB output_nondesc: 2,469,155 paths, 2835/2880 pairs; MCNS output_nondesc: 2,100,125 paths, 2410/2528 pairs; BANC output_nondesc: 1,487,723 paths, 2657/2784 pairs; FAFB output_desc: 4,408,725 paths, 4659/15040 pairs; MCNS output_desc: 4,938,624 paths, 5354/15328 pairs; BANC output_desc: 4,126,274 paths, 6102/14656 pairs.

**Gate.** No path fails `> 1 %`; every endpoint is a known scope label; 17,371 pair rows hit top-1000 or a budget, 17,368 of them carry an applied cutoff in `tables/pair_budget.csv` (the rest were budget-blocked at acceptance 0); 12,800 pairs have a shared path and none is 5 %-incomplete.

**Exact shared set.** input: 61 shared paths, 51 BANC-supported top-3 edges; output: 94,330 shared paths, 8,525 BANC-supported top-3 edges. Input shared is the single sensory-ascending type `SAxx02` only (38 paths); no secretory input type matches an MCNS source type exactly, so those modules stay per-dataset diagnostics.

**Pages.** 14 shared pages, 3 five-percent pages and 22 diagnostic pages. A diagnostic above 500 top-3 paths or 500 edges is split by its clock endpoint, at most 6 endpoint pages plus one `other` page.

**Data.** `tables/module_thresholds.csv` (29 retry rows with outcome), `tables/module_coverage.csv` (per-dataset paths/type-pairs/shared), `tables/module_network_summary.csv`, `tables/pair_budget.csv` (17,368 applied cutoffs), `tables/production_gate.csv`; `tables/<direction>/<module>/full_paths.csv` and the selected `1pct_top3`/`5pct_all` tables; `source_data/<direction>/<ds>/<module>_{edges,nodes}.csv` for the selected paths. Full per-dataset paths remain in the production roots.

**Caveat.** The exact shared match includes the native source label, so an input module whose FAFB and MCNS source types are spelled differently cannot produce a shared path even when the biology matches; only `sensory_ascending` survives at 1 %. The 1 % shared pages are dense by construction (top-3 per pair over hundreds of pairs); the per-type tables and the 5 % pages carry the readable subsets.

**Provenance split.** The three 1 % productions were launched through `105 --stage produce` from the clean DROCAT worktree `/private/tmp/drocat-clean-495a6ac5` (`495a6ac5`), the same generation as the 3 % run. This `122` process, its gate, BANC direct finding and the vispath rendering ran on the current `7482f314` tree (`drocat_dirty: false`); the 11 commits in between touch launcher/install paths and one vispath heatmap color-range state handler (no network-page code), not the 105 production lane.

**Rerun.** `python analysis/122_module_1pct_sparse.py` (after the three `1pct_sparse_*` productions).

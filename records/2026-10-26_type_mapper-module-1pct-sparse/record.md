# 122 — 1 % sparse-module retry  (2026-10-26)

**Question.** The 3 % exact type-level shared output was sparse; which sparse modules become visible at a 1 % gate, and which still need per-dataset diagnostics?

**Rule.** The per-module threshold table applies 1 % to the sparse input modules (`sensory_ascending`, the nine `secretory_*`) and to the output amines, `other_peptidergic`, `secretory_*` minus CAPA and the seven descending families. Dense modules stay at 3 % in the `../3pct/` generation; visceral stays MCNS-only at 2 %. No new discovery: the sparse productions inherit the group scope already materialized in their roots. 1 % page = top-3 per `(source type, target type)` pair; 5 % page = all accepted shared paths above 5 %.

**Productions (1 %).** FAFB input: 49,045 paths, 194/294 pairs; MCNS input: 34,308 paths, 299/588 pairs; BANC input: 38,274 paths, 212/567 pairs; FAFB output_nondesc: 1,497,031 paths, 1795/1869 pairs; MCNS output_nondesc: 1,263,597 paths, 1512/1638 pairs; BANC output_nondesc: 964,831 paths, 1652/1806 pairs; FAFB output_desc: 3,925,294 paths, 4178/9870 pairs; MCNS output_desc: 4,453,559 paths, 4882/10059 pairs; BANC output_desc: 3,915,047 paths, 5914/9618 pairs.

**Gate.** No path fails `> 1 %`; every endpoint is a known scope label; 14,233 pair rows hit top-1000 or a budget, 14,230 of them carry an applied cutoff in `tables/pair_budget.csv` (the rest were budget-blocked at acceptance 0); 9,874 pairs have a shared path and none is 5 %-incomplete.

**Exact shared set.** input: 38 shared paths, 38 BANC-supported top-3 edges; output: 71,875 shared paths, 7,203 BANC-supported top-3 edges. Input shared is the single sensory-ascending type `SAxx02` only (38 paths); no secretory input type matches an MCNS source type exactly, so those modules stay per-dataset diagnostics.

**Pages.** 13 shared pages, 4 five-percent pages and 22 diagnostic pages. A diagnostic above 500 top-3 paths or 500 edges is split by its clock endpoint, at most 6 endpoint pages plus one `other` page.

**Data.** `tables/module_thresholds.csv` (29 retry rows with outcome), `tables/module_coverage.csv` (per-dataset paths/type-pairs/shared), `tables/module_network_summary.csv`, `tables/pair_budget.csv` (14,230 applied cutoffs), `tables/production_gate.csv`; `tables/<direction>/<module>/full_paths.csv` and the selected `1pct_top3`/`5pct_all` tables; `source_data/<direction>/<ds>/<module>_{edges,nodes}.csv` for the selected paths. Full per-dataset paths remain in the production roots.

**Caveat.** The exact shared match includes the native source label, so an input module whose FAFB and MCNS source types are spelled differently cannot produce a shared path even when the biology matches; only `sensory_ascending` survives at 1 %. The 1 % shared pages are dense by construction (top-3 per pair over hundreds of pairs); the per-type tables and the 5 % pages carry the readable subsets.

**Provenance split.** The three 1 % productions were launched through `105 --stage produce` from the clean DROCAT worktree `/private/tmp/drocat-clean-495a6ac5` (`495a6ac5`), the same generation as the 3 % run. This `122` process, its gate, BANC direct finding and the vispath rendering ran on the current `323572bf` tree (`drocat_dirty: false`); the 11 commits in between touch launcher/install paths and one vispath heatmap color-range state handler (no network-page code), not the 105 production lane.

**Rerun.** `python analysis/122_module_1pct_sparse.py` (after the three `1pct_sparse_*` productions).

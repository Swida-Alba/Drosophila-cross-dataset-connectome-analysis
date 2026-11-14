# 116/117 — module 3 % production, source stores and per-module shared pages  (2026-10-25)

**Question.** Run the module→clock and clock→module lanes under the unified
3 % contract, keep each volume's production as analysis-ready source data,
and draw each module's FAFB+MCNS shared network with BANC direct edge support
plus a 5 % summary.

**Rule.** `103 --threshold 0.03`: one combined input and one combined output
production per volume, >=3 synapses, type-simple, exact realized
`min_ratio_adj > 3 %`, top-1000 per pair, scope `Lt = max(Lt_i)` + 1; input
allows clock relays, output stops at the first module target. `116` writes
per-volume paths/edges/nodes. `117` selects exact mapped FAFB+MCNS shared
paths, finds BANC direct type edges at >=3 synapses through DROCAT's direct
connection fetch, and renders only the direct-support view (solid supported,
dashed absent) with NT hue, strength alpha and MCNS+(FAFB) relay labels.
Visceral is MCNS-only at exact `> 2 %` with the same direct support.

**Production gate.** input FAFB: 56,908 paths, 179/378 pairs, 22 validation_cap / 189 no_path; input MCNS: 62,625 paths, 207/357 pairs, 24 validation_cap / 148 no_path; input BANC: 5,916 paths, 183/399 pairs, 24 validation_cap / 190 no_path; output FAFB: 12,090 paths, 183/483 pairs, 129 validation_cap / 277 no_path; output MCNS: 7,316 paths, 147/441 pairs, 114 validation_cap / 270 no_path; output BANC: 1,055 paths, 119/483 pairs, 129 validation_cap / 277 no_path.

**Shared set.** Input FAFB+MCNS **5,124 paths** across 9 modules; output
**324 paths** across 9 modules. Across the 10 input pages (9 F/M + visceral)
the union is **2,535 page-edges**, **1,376 BANC-supported** (54.3 %); across
the 9 output pages **305 page-edges**, **167 supported** (54.8 %). The
visceral 2 % page has **235 paths / 268 edges / 92 supported** (34.3 %).
Edges can repeat across per-module pages; the page's own edge table is the
unit. Exact all-three conserved paths are diagnostic here: 177 input
(other_peptidergic 50, thermo_hygro 127) and 6 output (descending_DNc); no
conserved page is rendered in this pass.

**Direct finding.** Input **52,742 bodyId connections → 820 canonical / 820
visual type edges**; output **9,267 → 96 / 96**. The fetch is
`_fetch_path_connections` at `min_synapse_num=3` over explicit source/
target bodyIds; module members use the census BANC bodyIds, clock
bodyIds the settled labels, and other neurons the AUTO mapper.

**Cutoffs (section 2.1).** Input FAFB 36 and MCNS 37 pairs hit top-1000;
the applied realized cutoffs span 3.009–4.295 % (shared max 4.295 %). Output has
**no top-1000 or budget cutoff**; its limit is the 6-hop discovery cap,
reported as `validation_cap`. Pair rows and the shared cutoff are in
`3pct/tables/pair_budget.csv`; no pair is budget-blocked with zero accepted.

**Visceral exception.** `visceral-to-clock_2pct_shared.html` uses the old
1 % MCNS production filtered to `> 2 %`. Both old capped visceral pairs
(DN1pC 1.0011 %, s-LNv 1.1474 %) bound below 2 %, so the 2 % subset is
complete and no cap binds at 2 %. 5 % subset: 0 paths (no 5 % page).

**Pages.** 19 main pages and 9 five-percent pages, 19 modules with a shared page; total 28 HTML files.

| direction | module | threshold | paths | edges | supported | 5% paths |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| input | dopamine | 3 % | 1,083 | 500 | 294 | 8 |
| input | octopamine_tyramine | 3 % | 2,096 | 703 | 295 | 104 |
| input | other_peptidergic | 3 % | 749 | 263 | 187 | 47 |
| input | sensory_ascending | 3 % | 3 | 12 | 6 | 0 |
| input | serotonin | 3 % | 23 | 40 | 19 | 0 |
| input | sleep_AstA1 | 3 % | 364 | 283 | 115 | 4 |
| input | sleep_ER2 | 3 % | 236 | 176 | 136 | 2 |
| input | sleep_ER5 | 3 % | 8 | 24 | 22 | 0 |
| input | thermo_hygro | 3 % | 562 | 266 | 210 | 83 |
| input | visceral | 2 % | 235 | 268 | 92 | 0 |
| output | descending_DNc | 3 % | 84 | 45 | 34 | 0 |
| output | octopamine_tyramine | 3 % | 6 | 15 | 12 | 2 |
| output | secretory_DH44 | 3 % | 25 | 35 | 18 | 0 |
| output | secretory_DILP | 3 % | 2 | 7 | 2 | 0 |
| output | secretory_DMS | 3 % | 8 | 23 | 9 | 0 |
| output | secretory_Hugin | 3 % | 1 | 7 | 3 | 0 |
| output | secretory_NSC_unknown | 3 % | 83 | 55 | 44 | 0 |
| output | sleep_ER2 | 3 % | 46 | 54 | 25 | 6 |
| output | sleep_ER5 | 3 % | 69 | 64 | 20 | 16 |

**Source stores (`116`).** Input FAFB 55,860 paths / 7,067 edges / 2,256
nodes; MCNS 62,625 / 8,356 / 2,673; BANC 5,518 / 1,803 / 814. Output FAFB
11,931 / 1,240 / 439; MCNS 7,316 / 1,005 / 387; BANC 1,018 / 363 / 174.
Counts are deduplicated by mapped path, so FAFB input is 55,860 of the
56,908 native paths (1,048 N-to-1 folds); the production gate is the native
count. Full per-module path/edge/node tables and 5 % tables are in
`data/clock-paths/modules/3pct/tables/`; direct edges are in
`tables/<direction>/direct_edges.csv`.

**Caveats.** (1) The input FAFB reaches 9 of 18 module sources and MCNS 17;
the nine secretory groups have no FAFB+MCNS shared input path at 3 %.
Output reaches 13/10/11 target groups in FAFB/MCNS/BANC and has 129/114/129
validation-capped pairs because of the 6-hop discovery cap; a capped pair is
not complete. (2) The first launch of `103` omitted
`--type-min-ratio-adj`, so discovery ran at DROCAT's 1 % default while the
scope table claimed 3 %; the run refused at production. That root is
archived at `archive/2026-10-25_superseded-module-3pct-wrong-threshold/`
and the fixed run re-ran discovery, scope and all six productions at 3 %.
(3) Per-dataset top-3 and conserved pages under `figures/group/` and
`figures/type/` are the pre-change 1 % generation and were not rebuilt;
the current deliverable is the shared direct-support view.

**Decisions.** Main shared = all accepted exact FAFB+MCNS paths (no top-3
filter), matching the photo 3 % production; 5 % = filter of the stored
shared paths, no pathfinding; BANC support = direct finding only; module
sources use the census BANC bodyIds, so a BANC relay that maps to a clock
or module label stays dataset-local.

**Provenance.** DROCAT `495a6ac5`, clean (`drocat_dirty=false`); scripts
`analysis/103_module_path_runs.py --threshold 0.03`,
`analysis/116_module_3pct_source_data.py`, and
`analysis/117_module_3pct_networks.py` (redrawn with `--reuse-direct` from
`tables/<direction>/direct_edges.csv` after the label fix).

**Not done / next.** Rebuild the legacy per-dataset top-3 and conserved
pages under the new grammar if requested; add a combined
`modules-to-clock`/`clock-to-modules` overview; no DROCAT change was needed.

**Criteria update 2026-10-26 — these group-level results are pre-change.**
The per-module rule now requires the page to show one node per
type-mapper-resolved native type (input source / output target), not one
merged module node, and to be built from a type-level production
(`<module group>::<canonical key>`) with the group-level 3 % scope inherited
and every pair `validation_cap`. The lane restores the **directional input/output sets minus sleep**:
original input modules + EB/FB (input-only) and original output modules.
The sleep module is removed (ER5/ER2 → EB, AstA1 → other_peptidergic);
EB/FB are at precedence 0. It selects the
**3 % page as top-3 per pair** and the **5 % page as all accepted shared
paths above 5 %**. These pages/tables use the old 18/21-group all-accepted
selection and merge each module into one node; they remain group-level
diagnostics and inputs to the rerun, not the current figure. The rerun is
pending.

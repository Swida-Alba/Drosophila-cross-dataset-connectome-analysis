# 204 — top-10 bilateral upstream neurons (2026-11-05)

**Question.** Top-10 strict bilateral non-clock upstream neurons
globally across all clock types, and standalone for DN1pA and
5th-LNv + LNd_CRY+_ITP+.

**Method.** Per dataset; rank by bilateral clock targets (sum
across the scope's clock types), ties by synapses. BANC columns
count FM-shared type edges of the row's upstream type.

**Top global.** FAFB SLP270 L 51, SLP270 R 47, AVLP594 R 34; MCNS SLP270 R 64, AN05B101 R 60, SLP270 L 59.

**Ranking by synapses vs coverage.** 6 of 10 types are in both top-10s; the synapse top-10 adds MeVPMe12, MeVPaMe1, aMe12, aMe4 and drops AVLP594, DNpe053, PRW041, SMP582. Table `29`.

**FM-shared type coverage.** SLP270 63.0 targets / 8 clock types; SMP509(SMP509a/SMP509b) 51.5 targets / 7 clock types; SMP082(CB0710) 45.0 targets / 8 clock types; AVLP594 39.0 targets / 5 clock types; AN05B101(AN_multi_92/AN_multi_97) 33.5 targets / 7 clock types.

**Two cell scopes.** The FM-shared edge a type carries counts every
gated cell of that type, including cells that reach a clock type on
one side only. `13` now carries both readings side by side and
`figures/top10_type_coverage_scope_whole_type` and
`..._scope_bilateral_cells` draw them on shared axes: over the
top-10, 379.5 → 371.0
targets and 6,943.5 → 6,531.5 synapses, with 80 of 394
contributing cells unilateral (`230` names them per cell). The
published ranking and every published column are unchanged — the
gate re-derives the whole-type numbers from the same cache and
refuses drift beyond 0.01, so the two scopes are one population
measured twice.

**Would the selection change?** global top-10 by coverage: changes. DN1pA top-3 by synapses: changes. 5th-LNv+LNd_CRY+_ITP+ top-3 by synapses: unchanged. s-CPDN3d1 top-3 by synapses: changes (+DNpe053, -SMP523). selected upstream node set: unchanged.

**Top-10 output share.** FM-shared edges 58.0/132.0 (43.9%); clock types reached 25.0/31.0 (80.6%); targets (FAFB+MCNS mean) 379.5/735.0 (51.6%); targets FAFB 352.0/692.0 (50.9%); targets MCNS 407.0/778.0 (52.3%); synapses (FAFB+MCNS mean) 6,943.5/17,744.0 (39.1%); synapses FAFB 5,774.0/14,135.0 (40.8%); synapses MCNS 8,113.0/21,353.0 (38.0%); BANC-supported edges 39.0/85.0 (45.9%).

**To-clock output fraction.** FAFB/top10 8,521/75,102 (11.35%; >=3 11.20%); FAFB/hub_additions 1,284/24,021 (5.35%; >=3 6.63%); FAFB/all_12 9,805/99,123 (9.89%; >=3 10.26%); MCNS/top10 11,468/114,399 (10.02%; >=3 9.84%); MCNS/hub_additions 1,354/26,445 (5.12%; >=3 5.88%); MCNS/all_12 12,822/140,844 (9.10%; >=3 9.21%); pooled/top10 19,989/189,501 (10.55%; >=3 10.34%); pooled/hub_additions 2,638/50,466 (5.23%; >=3 6.21%); pooled/all_12 22,627/239,967 (9.43%; >=3 9.61%).

**Pages.** `data/clock-upstream-2hop/bilateral/top10/figures/top10_bilateral_upstream_FAFB.png`; `data/clock-upstream-2hop/bilateral/top10/figures/top10_bilateral_upstream_FAFB.svg`; `data/clock-upstream-2hop/bilateral/top10/figures/top10_bilateral_upstream_MCNS.png`; `data/clock-upstream-2hop/bilateral/top10/figures/top10_bilateral_upstream_MCNS.svg`; `data/clock-upstream-2hop/bilateral/top10/figures/top10_type_coverage_FMshared.png`; `data/clock-upstream-2hop/bilateral/top10/figures/top10_type_coverage_FMshared.svg`; `data/clock-upstream-2hop/bilateral/top10/figures/top10_type_coverage_scope_whole_type.png`; `data/clock-upstream-2hop/bilateral/top10/figures/top10_type_coverage_scope_whole_type.svg`; `data/clock-upstream-2hop/bilateral/top10/figures/top10_type_coverage_scope_bilateral_cells.png`; `data/clock-upstream-2hop/bilateral/top10/figures/top10_type_coverage_scope_bilateral_cells.svg`.

**Provenance.** DROCAT `e83097109a5976fc45406ad6981ff9b4b44a5e10`,
dirty=False; script
`analysis/204_top10_bilateral_upstream.py`.

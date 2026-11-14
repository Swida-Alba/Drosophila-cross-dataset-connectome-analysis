# 204 — top-10 bilateral upstream neurons (2026-11-06)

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
`..._scope_bilateral_cells` draw them on shared axes, each page
descending from its own rank 1 and naming the type as that scope
involves it: over the
top-10, 379.5 → 371.0
targets and 6,943.5 → 6,531.5 synapses, with 10 of 82 distinct contributing neurons
unilateral (`230` names them per cell). Where a native group is unilateral everywhere it touches, the restricted page drops it from the name: AN05B101(AN_multi_92/AN_multi_97) -> AN05B101(AN_multi_92). The gate proves every native `13` names is present in the whole-type walk, so a restricted name can only shrink. The published ranking and every published column are unchanged — the gate re-derives the whole-type numbers from the same cache and refuses drift beyond 0.01, so the two scopes are one population measured twice.

**Would the selection change?** global top-10 by coverage: changes. DN1pA top-3 by synapses: changes. 5th-LNv+LNd_CRY+_ITP+ top-3 by synapses: unchanged. s-CPDN3d1 top-3 by synapses: changes (+DNpe053, -SMP523). selected upstream node set: unchanged.

**Single-scope view of the shipped selection.** `43` is the 14 selected types (10 top-10 + 4 hub additions) counted over only the strict bilateral cells, ranked within the 14: SLP270 63.0, SMP509(SMP509a/SMP509b) 51.0, SMP082(CB0710) 42.0 … down to 6.5; 109 bilateral neurons in total. The gate sums `41`'s per-edge bilateral columns and requires the ten shared rows to equal `13`'s `*_bilateral_cells` values, so the 14-type table is a re-grouping of published numbers. `44` gives the pool share at the same scope: FM-shared edges with a bilateral cell 68.0/132.0 (51.5%); clock types reached 27.0/31.0 (87.1%); targets (FAFB+MCNS mean) 411.5/705.5 (58.3%); targets FAFB 380.0/655.0 (58.0%); targets MCNS 443.0/756.0 (58.6%); synapses (FAFB+MCNS mean) 7,481.5/16,389.0 (45.6%); synapses FAFB 6,073.0/12,854.0 (47.2%); synapses MCNS 8,890.0/19,924.0 (44.6%); BANC-supported bilateral edges 43.0/85.0 (50.6%); strict bilateral neurons 109.0/402.0 (27.1%). Page `top14_type_coverage_bilateral_cells` draws `43`, tagging the additions `[+hub]` and any published type whose rank moved inside the 14.

**Hub split.** `45` separates the same population by hub group: DN1pA 5 types (shipped top-3 SMP285, SMP523, PRW041); 5th-LNv+LNd_CRY+_ITP+ 2 types (shipped top-3 aMe12, MeVPLo2); s-CPDN3d1 5 types (shipped top-3 SMP517, SMP538, SMP523); other clock 0 types (shipped top-3 ). 4 rows are types in both a hub's shipped top-3 and the published top-10: DN1pA←SMP523, DN1pA←PRW041, s-CPDN3d1←SMP517, s-CPDN3d1←SMP523. Page `top14_upstream_types_by_hub_bilateral_cells` draws the four panels; the gates require each re-derived top-3 to cover `15`'s additions for that hub and the additions overall to equal the shipped set.

**Top-10 output share.** FM-shared edges 58.0/132.0 (43.9%); clock types reached 25.0/31.0 (80.6%); targets (FAFB+MCNS mean) 379.5/735.0 (51.6%); targets FAFB 352.0/692.0 (50.9%); targets MCNS 407.0/778.0 (52.3%); synapses (FAFB+MCNS mean) 6,943.5/17,744.0 (39.1%); synapses FAFB 5,774.0/14,135.0 (40.8%); synapses MCNS 8,113.0/21,353.0 (38.0%); BANC-supported edges 39.0/85.0 (45.9%).

**To-clock output fraction, corrected scope.** The hub additions are now read from `15`'s `hub_group`, so the combined scope is the shipped 14-type selection (all_14), not the hardcoded `aMe12 + MeVPLo2` / `all_12` the table carried since before the top-3-by-synapses rule; `18`/`19` also gained the `*_bilateral_cells` columns, and two standalone pages (`top10_clock_output_share_whole_type`, `..._bilateral_cells`) draw the share per type.
**To-clock output fraction.** FAFB/top10 8,521/75,102 (11.35%; >=3 11.20%); FAFB/hub_additions 2,028/32,534 (6.23%; >=3 6.82%); FAFB/all_14 10,549/107,636 (9.80%; >=3 10.00%); MCNS/top10 11,468/114,399 (10.02%; >=3 9.84%); MCNS/hub_additions 2,198/34,910 (6.30%; >=3 6.92%); MCNS/all_14 13,666/149,309 (9.15%; >=3 9.24%); pooled/top10 19,989/189,501 (10.55%; >=3 10.34%); pooled/hub_additions 4,226/67,444 (6.27%; >=3 6.88%); pooled/all_14 24,215/256,945 (9.42%; >=3 9.54%).

**Pages.** `data/clock-upstream-2hop/bilateral/top10/figures/top10_bilateral_upstream_FAFB.png`; `data/clock-upstream-2hop/bilateral/top10/figures/top10_bilateral_upstream_FAFB.svg`; `data/clock-upstream-2hop/bilateral/top10/figures/top10_bilateral_upstream_MCNS.png`; `data/clock-upstream-2hop/bilateral/top10/figures/top10_bilateral_upstream_MCNS.svg`; `data/clock-upstream-2hop/bilateral/top10/figures/top10_type_coverage_FMshared.png`; `data/clock-upstream-2hop/bilateral/top10/figures/top10_type_coverage_FMshared.svg`; `data/clock-upstream-2hop/bilateral/top10/figures/top10_type_coverage_scope_whole_type.png`; `data/clock-upstream-2hop/bilateral/top10/figures/top10_type_coverage_scope_whole_type.svg`; `data/clock-upstream-2hop/bilateral/top10/figures/top10_type_coverage_scope_bilateral_cells.png`; `data/clock-upstream-2hop/bilateral/top10/figures/top10_type_coverage_scope_bilateral_cells.svg`.

**Provenance.** DROCAT `e83097109a5976fc45406ad6981ff9b4b44a5e10`,
dirty=False; script
`analysis/204_top10_bilateral_upstream.py`.

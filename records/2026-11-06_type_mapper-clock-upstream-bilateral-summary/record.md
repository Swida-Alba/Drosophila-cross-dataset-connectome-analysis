# 231 — bilateral clock-upstream summary, one scope (2026-11-06)

**Question.** Make every file in `data/clock-upstream-2hop/bilateral-upstream-summary/` carry the same population — the 14 top-10 + hub upstream types — and the same cell scope: only the neurons that project bilaterally to the clock.

**Result.** 14 tables and 11 figure files at that scope: 14 types, 68 FM-shared edges, 109 bilateral neurons in FAFB+male-CNS, coverage 6.5–63.0 targets, all-14 to-clock share 9.94%, pooled symmetry 0.936.

**How each file got there.** Copies (hash-identical): tables/01_coverage_top14_bilateral_cells.csv, tables/02_upstream_types_by_hub.csv, tables/03_selection_replay_by_scope.csv, tables/04_pool_share_bilateral_cells.csv, tables/14_upstream_clock_matrix_bilateral_cells.csv, tables/08_symmetry_by_neuron.csv, tables/09_symmetry_summary.csv, tables/10_symmetry_by_type_and_volume.csv, tables/11_symmetry_by_type_merged.csv, figures/coverage_top14_bilateral_cells.png, figures/coverage_top14_bilateral_cells.svg, figures/upstream_types_by_hub_bilateral_cells.png, figures/upstream_types_by_hub_bilateral_cells.svg, figures/output_to_clock_share_bilateral_cells.png, figures/output_to_clock_share_bilateral_cells.svg, figures/upstream_clock_matrix_bilateral_cells_heatmap.html, figures/symmetry_factor_by_type.png, figures/symmetry_factor_by_type.svg, figures/symmetry_by_neuron_pooled.png, figures/symmetry_by_neuron_pooled.svg. Projections (rows and columns restricted, every retained value compared to its source cell): tables/05_fmshared_edges_top14_bilateral_cells.csv, tables/06_to_clock_output_fraction_by_type.csv, tables/07_to_clock_output_fraction_summary.csv, tables/12_bilateral_cell_population.csv, tables/13_bilateral_cells_per_type.csv.

**New published inputs.** `204` gained `43_top14_coverage_bilateral_cells.csv` (the 14 types on one scope, gated to reproduce `13`'s bilateral columns for the ten), `44_pool_share_bilateral_cells.csv` and the page `top14_type_coverage_bilateral_cells`; `29` gained `rank_synapses_bilateral_cells`. Every other published table and figure of the lane is byte-identical to the previous generation.

**Gates.** The folder's edge set equals `205`'s shipped network edges; `01`'s neuron counts equal the audit's bilateral cells per type; the symmetry rows are exactly the population table's FAFB/male-CNS cells; no table carries a type outside the 14 or a whole-type column; every projection equals its source cell for cell.

**Selection, as the records state it.**
- population: the 14 selected upstream types, counted over their **strict bilateral cells only** — 109 neurons, 68 FM-shared edges, 27 clock types (`193`'s definition, `204`'s table `43`);
- coverage: ordinal rank by FAFB+MCNS mean bilateral clock targets on those cells, 6.5–63.0 targets (`tables/01`);
- selection: the published top-10 plus the hub additions MeVPLo2, SMP285, SMP538, aMe12 — each hub's top-3 by FM-mean synapses into it (`205`, 2026-11-05);
- to-clock output: 9.94% of the 14 types' outgoing synapses reach a clock neuron, over the bilateral cells (`tables/06`, `07`);
- symmetry: 109 bilateral neurons, pooled contra/ipsi 0.936 (`tables/08`–`11`);
- network matrix: `tables/14` and its interactive page `figures/upstream_clock_matrix_bilateral_cells_heatmap.html` draw the 14 × 27 upstream-type × clock-type matrix on the same bilateral cells — 68 filled cells, 7,481.5 FM-mean synapses (the whole-type page carries 8,122.0);
- grouping: priority DN1pA > 5th-LNv+LNd > s-CPDN3d1 > others, SMP523 stays with DN1pA (`219`, 2026-11-05).
- hub split: DN1pA 5 types (2 in the hub's shipped top-3 that are also top-10), 5th-LNv+LNd_CRY+_ITP+ 2 types (0 in the hub's shipped top-3 that are also top-10), s-CPDN3d1 5 types (2 in the hub's shipped top-3 that are also top-10), others 3 (top-10 types that reach no hub clock) (`tables/02`);

**Provenance.** DROCAT `0437e855dda5d341720bd3e20de7a84178f09042`, dirty=False; script `analysis/231_upstream_bilateral_summary.py`. Nothing is measured here — the numbers are the published ones, re-scoped.

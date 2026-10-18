# 66 — clock conservation + transmitter heatmaps  (2026-10-18)

**Question.** Render each clock↔clock connection's conservation class (one / two / three datasets) and the transmitter agreement as connection heatmaps using DROCAT's per-cell fill API.
**Script.** `analysis/66_clock_conservation_heatmap.py`.
**Backend.** `vispath_pkg.VisualizePath(...).build_network().create_heatmap(cell_fill, cell_outline, fill_scale, fill_label, fill_value, fill_range)` — the feature requested in `DROCAT_issue_heatmap_per_cell_style.md`, shipped in DROCAT `798c025d`; ramps and parallel bars are later DROCAT commits.
**Why direct, not the analyzer producer:** `visualize_conserved_paths` styles only the all-3-conserved subset (every cell would be filled AND outlined); this builds the class map from `64`'s all-three run and `65`'s tracked table and supplies the maps itself.

**Figures.**
- conservation: `data/clock-network/figures/clock_conservation_heatmap_heatmap.html` — fill = number of datasets carrying the edge at the >=3 floor: **unique 1 70** (Greys), **shared by 2 69** (Greens), **conserved in 3 117** (Oranges), and **185** of the 441 pairs carried by nobody (pure white). Inside each class the shade follows the edge's mean synapse count over the datasets that carry it, on ONE shared 0..800 domain whose ramps start at white; the three parallel colourbars are the value scale.

- colour mixer: `data/clock-network/figures/clock_conservation_colormixer_heatmap.html` — the same grid and 0..800 domain, with the three theme hues mixed as LIGHT (linear-RGB average) by which datasets carry the edge: orange FAFB, blue male-CNS, green BANC, and the pair/trio mixes, each shaded from white at 0 to the mix at 800. One colourbar per membership class.


**Per-volume transmitter pages** (ramp: theme at 0, NT at 800): `data/clock-network/figures/clock_network_FAFB_transmitter_heatmap.html`, `data/clock-network/figures/clock_network_MCNS_transmitter_heatmap.html`, `data/clock-network/figures/clock_network_BANC_transmitter_heatmap.html` — FAFB: acetylcholine 39, glutamate 141, mixed 1, serotonin 22, unknown 5; MCNS: acetylcholine 72, glutamate 130, unknown 5; BANC: acetylcholine 25, dopamine 28, gaba 2, glutamate 89, mixed 3, unknown 2.

**Per-volume pages** (same 0..800 domain, two-point white -> theme): `data/clock-network/figures/clock_network_FAFB_heatmap.html` (#FF7F0E), `data/clock-network/figures/clock_network_MCNS_heatmap.html` (#1F77B4), `data/clock-network/figures/clock_network_BANC_heatmap.html` (#2CA02C).
- transmitter: `data/clock-network/figures/clock_transmitter_heatmap.html` — the **conserved-in-3** edges filled by the transmitter named by **at least two of FAFB / male-CNS / BANC** (each votes with its bodyId majority after dropping unknown/unclear), shaded by synapse strength; **45 cells are outlined** because exactly two datasets agree, and **grey** marks the rest (three different known calls, or unknown). The ramps are the user's saved UI colormaps (glutamate `#8accff` → `#32d262`, acetylcholine `#ffe229` → `#ff5005`; no agreement `#4c4848`), and the page keeps the storage key those settings were saved under, so the saved scale/ranges/metric reload in the browser. Tally: acetylcholine 41, glutamate 75, no agreement 1.

**Reproduce.** `DROOT=<drocat>; PYTHONNOUSERSITE=1 PYTHONPATH="$DROOT/src:$DROOT:$DROOT/vispath-subproject/src" <env py> analysis/66_clock_conservation_heatmap.py`.

**Why v42 (2026-10-18).** The user reported `DN2→DN2` blank on the
transmitter page. The saved UI state named its no-agreement colour
(`#4c4848`), and `cellStyleColorFor` returned it, but the parallel-class
renderer built traces only for categories with a ramp, so the flat cell fell
through to the white base. DROCAT `08f691f` paints flat categories from the
field colour map in a masked trace (no extra bar). The page is re-rendered
with the user's saved ramps (glutamate `#8accff`→`#32d262`, acetylcholine
`#ffe229`→`#ff5005`) and no-agreement `#4c4848`; the storage key is pinned to
`heatmap_settings_clock_transmitter_heatmap#20261018214925` so the saved
scale (sqrt), metric (ratio_adj), cell-value view and `ratio_adj` ranges
[0,0.3] reload in the browser — verified by injecting the saved state into a
fresh CDP profile. The other eight pages were restored to their committed
bytes after the run (only the storage-key timestamps had moved).

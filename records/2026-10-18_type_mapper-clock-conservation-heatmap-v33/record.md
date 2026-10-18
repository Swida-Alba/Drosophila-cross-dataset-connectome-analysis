# 66 — clock conservation + transmitter heatmaps  (2026-10-18)

**Question.** Render each clock↔clock connection's conservation class (one / two / three datasets) and the transmitter agreement as connection heatmaps using DROCAT's per-cell fill API.
**Script.** `analysis/66_clock_conservation_heatmap.py`.
**Backend.** `vispath_pkg.VisualizePath(...).build_network().create_heatmap(cell_fill, cell_outline, fill_scale, fill_label, fill_value, fill_range)` — the feature requested in `DROCAT_issue_heatmap_per_cell_style.md`, shipped in DROCAT `798c025d`; ramps and parallel bars are later DROCAT commits.
**Why direct, not the analyzer producer:** `visualize_conserved_paths` styles only the all-3-conserved subset (every cell would be filled AND outlined); this builds the class map from `64`'s all-three run and `65`'s tracked table and supplies the maps itself.

**Figures.**
- conservation: `data/clock-network/figures/clock_conservation_heatmap_heatmap.html` — fill = number of datasets carrying the edge at the >=3 floor: **unique 1 70** (Greys), **shared by 2 69** (Greens), **conserved in 3 117** (Oranges), and **185** of the 441 pairs carried by nobody (pure white). Inside each class the shade follows the edge's mean synapse count over the datasets that carry it, on ONE shared 0..800 domain whose ramps start at white; the three parallel colourbars are the value scale.

- colour mixer: `data/clock-network/figures/clock_conservation_colormixer_heatmap.html` — the same grid and 0..800 domain, with the three theme hues mixed as LIGHT (linear-RGB average) by which datasets carry the edge: orange FAFB, blue male-CNS, green BANC, and the pair/trio mixes, each shaded from white at 0 to the mix at 800. One colourbar per membership class.


**Per-volume transmitter pages** (ramp: theme at 0, NT at 800): `data/clock-network/figures/clock_network_FAFB_transmitter_heatmap.html`, `data/clock-network/figures/clock_network_MCNS_transmitter_heatmap.html`, `data/clock-network/figures/clock_network_BANC_transmitter_heatmap.html` — FAFB: acetylcholine 39, glutamate 141, mixed 1, serotonin 22, unknown 153; MCNS: acetylcholine 72, glutamate 130, unknown 142; BANC: acetylcholine 25, dopamine 28, gaba 2, glutamate 89, mixed 3, unknown 2.

**Per-volume pages** (same 0..800 domain, two-point white -> theme): `data/clock-network/figures/clock_network_FAFB_heatmap.html` (#FF7F0E), `data/clock-network/figures/clock_network_MCNS_heatmap.html` (#1F77B4), `data/clock-network/figures/clock_network_BANC_heatmap.html` (#2CA02C).
- transmitter: `data/clock-network/figures/clock_transmitter_heatmap_heatmap.html` — the **conserved-in-3** edges coloured by the FAFB + male-CNS majority vote (unknown/unclear dropped), with **23 outlined cells** where BANC's known majority differs (acetylcholine 22, disagreed 19, glutamate 75, unknown 1), in vispath's network NT palette; dataset disagreement is dark grey, a bodyId-mixed type-edge light grey.

**Reproduce.** `DROOT=<drocat>; PYTHONNOUSERSITE=1 PYTHONPATH="$DROOT/src:$DROOT:$DROOT/vispath-subproject/src" <env py> analysis/66_clock_conservation_heatmap.py`.

**Why v33 (2026-10-18).** Re-rendered after the connection-ratio inspection
(`records/2026-10-18_type_mapper-intra-clock-baseline-network-v4/record.md`):
DROCAT `020c32eb` corrected the F9 denominator for the two BANC label/native-type
collisions (`APDN3`, `DN1pA`), so 14 BANC type-edges carry a corrected
`connection_ratio`. The weight-encoded pages, the class counts (70/69/117), the
per-volume transmitter tallies and the 23 outlines are unchanged; the diff is the
`ratio` metric data on the BANC per-volume pages and the union means of the two
affected targets on the shared pages. The export's `connection_ratio_adj` equals
`connection_ratio` in every row of this generation (BANC's release is itself
floored at 3 synapses; FAFB/male-CNS run at 1), so an "Adjusted Ratio" metric
would be a duplicate and is deliberately not offered. Superseded record:
`archive/2026-10-18_superseded-clock-ratio-denominators/records/`.

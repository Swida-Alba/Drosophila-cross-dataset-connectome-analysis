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
- transmitter: `data/clock-network/figures/clock_transmitter_heatmap_heatmap.html` — the **conserved-in-3** edges coloured by the FAFB + male-CNS majority vote (unknown/unclear dropped), with **23 outlined cells** where BANC's known majority differs (acetylcholine 22, disagreed 19, glutamate 75, unknown 1), in vispath's network NT palette; dataset disagreement is dark grey, a bodyId-mixed type-edge light grey.

**Reproduce.** `DROOT=<drocat>; PYTHONNOUSERSITE=1 PYTHONPATH="$DROOT/src:$DROOT:$DROOT/vispath-subproject/src" <env py> analysis/66_clock_conservation_heatmap.py`.

**Why v38 (2026-10-18).** Re-rendered from the unified **≥3** generation
(`63` v5): the per-volume matrices lose their sub-3 edges — FAFB **208**
(was 356), male-CNS **207** (was 344), BANC **149** unchanged, all 21/21
labels, every weight ≥3. The shared conservation/mixer/transmitter pages are
**unchanged** because `64`'s standard lanes and `65` were already at ≥3 (256
union, 70/69/117, 23 outlines). On the FAFB and male-CNS pages the third metric
now matters: `connection_ratio_adj` differs from the threshold-free
`connection_ratio` on **all 208 / 207 rows** (max 0.107 / 0.062); BANC's 149
rows remain equal because its release is itself 3-floored. UI-checked in
Chrome: three metric options on every page, the adjusted bar spans 0–1,
clean console. A same-stamp sibling run's manifest is preserved beside this
record as `run_manifest-v38.json`; the figures on disk are this run's.

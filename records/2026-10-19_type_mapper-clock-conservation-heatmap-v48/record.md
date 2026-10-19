# 66 — clock conservation + transmitter heatmaps  (2026-10-19)

**Question.** Render each clock↔clock connection's conservation class (one / two / three datasets) and the transmitter agreement as connection heatmaps using DROCAT's per-cell fill API.
**Script.** `analysis/66_clock_conservation_heatmap.py`.
**Backend.** `vispath_pkg.VisualizePath(...).build_network().create_heatmap(cell_fill, cell_outline, fill_scale, fill_label, fill_value, fill_range)` — the feature requested in `DROCAT_issue_heatmap_per_cell_style.md`, shipped in DROCAT `798c025d`; ramps and parallel bars are later DROCAT commits.
**Why direct, not the analyzer producer:** `visualize_conserved_paths` styles only the all-3-conserved subset (every cell would be filled AND outlined); this builds the class map from `64`'s all-three run and `65`'s tracked table and supplies the maps itself.

**Figures.**
- conservation: `data/clock-network/figures/clock_conservation_heatmap_heatmap.html` — fill = number of datasets carrying the edge at the >=3 floor: **unique 1 70** (Greys), **shared by 2 69** (Greens), **conserved in 3 117** (Oranges), and **185** of the 441 pairs carried by nobody (pure white). Inside each class the shade follows the edge's mean synapse count over the datasets that carry it, on ONE shared 0..800 domain whose ramps start at white; the three parallel colourbars are the value scale.

- colour mixer: `data/clock-network/figures/clock_conservation_colormixer_heatmap.html` — the same grid and 0..800 domain, with the three theme hues mixed as LIGHT (linear-RGB average) by which datasets carry the edge: orange FAFB, blue male-CNS, green BANC, and the pair/trio mixes, each shaded from white at 0 to the mix at 800. One colourbar per membership class.


**Per-volume transmitter pages** (dominant known transmitter; white -> NT ramps; dotted outline = not 100% consistent within the pair): `data/clock-network/figures/clock_network_FAFB_transmitter_heatmap.html`, `data/clock-network/figures/clock_network_MCNS_transmitter_heatmap.html`, `data/clock-network/figures/clock_network_BANC_transmitter_heatmap.html` — FAFB: acetylcholine 39, glutamate 141, mixed 1, serotonin 22, unknown 5; 40 dotted; MCNS: acetylcholine 72, glutamate 130, unknown 5; 0 dotted; BANC: acetylcholine 25, dopamine 28, gaba 2, glutamate 89, mixed 3, unknown 2; 26 dotted. All three carry the custom BANC preset: white-based ramps for glutamate (#ffffff→#32d262), acetylcholine (#ffffff→#ffbb00), unknown (#ffffff→#000000) and mixed (#ffffff→#00eeff), metric Adj. Ratio, scale sqrt, and every category ceiling at 30% (0.3).

**Per-volume pages** (same 0..800 domain, two-point white -> theme): `data/clock-network/figures/clock_network_FAFB_heatmap.html` (#FF7F0E), `data/clock-network/figures/clock_network_MCNS_heatmap.html` (#1F77B4), `data/clock-network/figures/clock_network_BANC_heatmap.html` (#2CA02C).
- transmitter: `data/clock-network/figures/clock_transmitter_heatmap.html` — the **conserved-in-3** edges filled by the transmitter named by **at least two of FAFB / male-CNS / BANC** (each votes with its bodyId majority after dropping unknown/unclear), shaded by synapse strength; **45 cells are outlined** because exactly two datasets agree, and **grey** marks the rest (three different known calls, or unknown). The ramps are the user's saved UI colormaps (glutamate `#8accff` → `#32d262`, acetylcholine `#ffe229` → `#ff5005`; no agreement's own standalone grey bar, both endpoints `#4c4848`), and the page keeps the storage key those settings were saved under, so the saved scale/ranges/metric reload in the browser. Tally: acetylcholine 41, glutamate 75, no agreement 1.

**Reproduce.** `DROOT=<drocat>; PYTHONNOUSERSITE=1 PYTHONPATH="$DROOT/src:$DROOT:$DROOT/vispath-subproject/src" <env py> analysis/66_clock_conservation_heatmap.py`.

**Why v48 (2026-10-19).** Adjacent dotted cells each drew a full rectangle, so
a shared edge carried two dot patterns that overlapped into a solid-looking
line. DROCAT `fb6feabe` emits dashed outlines as edge segments and draws a
shared edge **once** (owned by the upper/left cell); solid outlines keep their
rectangles. Measured in Chrome: the BANC page has **97** dashed segments and
the FAFB page **137**, with **0 duplicate segment coordinates** (the old
per-cell frames would have drawn 104 and 160); a three-cell harness draws 10,
also with no duplicates. The custom BANC preset still loads on all three pages
(Adj. Ratio, sqrt, the four ramps, ceiling 0.3). The other matrix pages were
restored to their prior bytes; the three preset pages have new keys. Clean
`fb6feabe`, `drocat_dirty: false`.

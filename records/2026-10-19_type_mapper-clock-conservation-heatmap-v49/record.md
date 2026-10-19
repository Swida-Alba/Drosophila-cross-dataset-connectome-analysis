# 66 — clock conservation + transmitter heatmaps  (2026-10-19)

**Question.** Render each clock↔clock connection's conservation class (one / two / three datasets) and the transmitter agreement as connection heatmaps using DROCAT's per-cell fill API.
**Script.** `analysis/66_clock_conservation_heatmap.py`.
**Backend.** `vispath_pkg.VisualizePath(...).build_network().create_heatmap(cell_fill, cell_outline, fill_scale, fill_label, fill_value, fill_range)` — the feature requested in `DROCAT_issue_heatmap_per_cell_style.md`, shipped in DROCAT `798c025d`; ramps and parallel bars are later DROCAT commits.
**Why direct, not the analyzer producer:** `visualize_conserved_paths` styles only the all-3-conserved subset (every cell would be filled AND outlined); this builds the class map from `64`'s all-three run and `65`'s tracked table and supplies the maps itself.

**Figures.**
- conservation: `data/clock-network/figures/clock_conservation_heatmap_heatmap.html` — fill = number of datasets carrying the edge at the >=3 floor: **unique 1 70** (Greys), **shared by 2 69** (Greens), **conserved in 3 117** (Oranges), and **185** of the 441 pairs carried by nobody (pure white). Inside each class the shade follows the edge's mean synapse count over the datasets that carry it, on ONE shared 0..800 domain whose ramps start at white; the three parallel colourbars are the value scale.

- colour mixer: `data/clock-network/figures/clock_conservation_colormixer_heatmap.html` — the same grid and 0..800 domain, with the three theme hues mixed as LIGHT (linear-RGB average) by which datasets carry the edge: orange FAFB, blue male-CNS, green BANC, and the pair/trio mixes, each shaded from white at 0 to the mix at 800. One colourbar per membership class.


**Per-volume transmitter pages** (dominant known transmitter; white -> NT ramps; dotted outline = not 100% consistent within the pair): `data/clock-network/figures/clock_network_FAFB_transmitter_heatmap.html`, `data/clock-network/figures/clock_network_MCNS_transmitter_heatmap.html`, `data/clock-network/figures/clock_network_BANC_transmitter_heatmap.html` — FAFB: ACh 39, Glut 141, Ser 22, mixed 1, unknown 5; 40 dotted; MCNS: ACh 72, Glut 130, unknown 5; 0 dotted; BANC: ACh 25, DA 28, GABA 2, Glut 89, mixed 3, unknown 2; 26 dotted. Transmitter labels are abbreviated (ACh, Glut, Ser, DA, GABA); the row/column names are drawn in each volume's theme colour. All three carry the custom BANC preset: white-based ramps for Glut (#ffffff→#32d262), ACh (#ffffff→#ffbb00), unknown (#ffffff→#000000) and mixed (#ffffff→#00eeff), metric Adj. Ratio, scale sqrt, and every category ceiling at 30% (0.3).

**Per-volume pages** (same 0..800 domain, two-point white -> theme): `data/clock-network/figures/clock_network_FAFB_heatmap.html` (#FF7F0E), `data/clock-network/figures/clock_network_MCNS_heatmap.html` (#1F77B4), `data/clock-network/figures/clock_network_BANC_heatmap.html` (#2CA02C).
- transmitter: `data/clock-network/figures/clock_transmitter_heatmap.html` — the **conserved-in-3** edges filled by the transmitter named by **at least two of FAFB / male-CNS / BANC** (each votes with its bodyId majority after dropping unknown/unclear), shaded by synapse strength; **45 cells are outlined** because exactly two datasets agree, and **grey** marks the rest (three different known calls, or unknown). The ramps are the user's saved UI colormaps (glutamate `#8accff` → `#32d262`, acetylcholine `#ffe229` → `#ff5005`; no agreement's own standalone grey bar, both endpoints `#4c4848`), and the page keeps the storage key those settings were saved under, so the saved scale/ranges/metric reload in the browser. Tally: acetylcholine 41, glutamate 75, no agreement 1.

**Reproduce.** `DROOT=<drocat>; PYTHONNOUSERSITE=1 PYTHONPATH="$DROOT/src:$DROOT:$DROOT/vispath-subproject/src" <env py> analysis/66_clock_conservation_heatmap.py`.

**Why v49 (2026-10-19).** The user asked for the short transmitter names
**ACh / Glut / Ser / DA / GABA** on the per-volume transmitter pages, and for
each of the six per-volume heatmaps' row/column names to be drawn in the
dataset theme colour. The script maps the known NT labels to the abbreviations
(unknown/mixed unchanged) and post-processes the Plotly layout's x/y tickfont
to the volume theme (#FF7F0E / #1F77B4 / #2CA02C); the baked BANC preset keys
follow the abbreviations (Glut/ACh/unknown/mixed; ranges ACh/Glut/Ser/DA/GABA
× ratio/ratio_adj at 0.3). Verified in Chrome: BANC tick labels
`rgb(44,160,44)`, FAFB `rgb(255,127,14)`, MCNS `rgb(31,119,180)`; categories
ACh/Glut/Ser/DA/GABA; metric `ratio_adj` and sqrt; preset ranges still 0.3.
The dotted outlines and shared-edge dedup are unchanged. The other matrix
pages were restored to their prior bytes; the six per-volume pages have new
keys. Clean `fb6feabe`, `drocat_dirty: false`.

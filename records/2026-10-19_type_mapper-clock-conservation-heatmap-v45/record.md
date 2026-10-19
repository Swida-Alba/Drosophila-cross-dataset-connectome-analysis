# 66 — clock conservation + transmitter heatmaps  (2026-10-19)

**Question.** Render each clock↔clock connection's conservation class (one / two / three datasets) and the transmitter agreement as connection heatmaps using DROCAT's per-cell fill API.
**Script.** `analysis/66_clock_conservation_heatmap.py`.
**Backend.** `vispath_pkg.VisualizePath(...).build_network().create_heatmap(cell_fill, cell_outline, fill_scale, fill_label, fill_value, fill_range)` — the feature requested in `DROCAT_issue_heatmap_per_cell_style.md`, shipped in DROCAT `798c025d`; ramps and parallel bars are later DROCAT commits.
**Why direct, not the analyzer producer:** `visualize_conserved_paths` styles only the all-3-conserved subset (every cell would be filled AND outlined); this builds the class map from `64`'s all-three run and `65`'s tracked table and supplies the maps itself.

**Figures.**
- conservation: `data/clock-network/figures/clock_conservation_heatmap_heatmap.html` — fill = number of datasets carrying the edge at the >=3 floor: **unique 1 70** (Greys), **shared by 2 69** (Greens), **conserved in 3 117** (Oranges), and **185** of the 441 pairs carried by nobody (pure white). Inside each class the shade follows the edge's mean synapse count over the datasets that carry it, on ONE shared 0..800 domain whose ramps start at white; the three parallel colourbars are the value scale.

- colour mixer: `data/clock-network/figures/clock_conservation_colormixer_heatmap.html` — the same grid and 0..800 domain, with the three theme hues mixed as LIGHT (linear-RGB average) by which datasets carry the edge: orange FAFB, blue male-CNS, green BANC, and the pair/trio mixes, each shaded from white at 0 to the mix at 800. One colourbar per membership class.


**Per-volume transmitter pages** (dominant known transmitter; white -> NT ramps; dotted outline = not 100% consistent within the pair): `data/clock-network/figures/clock_network_FAFB_transmitter_heatmap.html`, `data/clock-network/figures/clock_network_MCNS_transmitter_heatmap.html`, `data/clock-network/figures/clock_network_BANC_transmitter_heatmap.html` — FAFB: acetylcholine 39, glutamate 141, mixed 1, serotonin 22, unknown 5; 40 dotted; MCNS: acetylcholine 72, glutamate 130, unknown 5; 0 dotted; BANC: acetylcholine 25, dopamine 28, gaba 2, glutamate 89, mixed 3, unknown 2; 26 dotted.

**Per-volume pages** (same 0..800 domain, two-point white -> theme): `data/clock-network/figures/clock_network_FAFB_heatmap.html` (#FF7F0E), `data/clock-network/figures/clock_network_MCNS_heatmap.html` (#1F77B4), `data/clock-network/figures/clock_network_BANC_heatmap.html` (#2CA02C).
- transmitter: `data/clock-network/figures/clock_transmitter_heatmap.html` — the **conserved-in-3** edges filled by the transmitter named by **at least two of FAFB / male-CNS / BANC** (each votes with its bodyId majority after dropping unknown/unclear), shaded by synapse strength; **45 cells are outlined** because exactly two datasets agree, and **grey** marks the rest (three different known calls, or unknown). The ramps are the user's saved UI colormaps (glutamate `#8accff` → `#32d262`, acetylcholine `#ffe229` → `#ff5005`; no agreement's own standalone grey bar, both endpoints `#4c4848`), and the page keeps the storage key those settings were saved under, so the saved scale/ranges/metric reload in the browser. Tally: acetylcholine 41, glutamate 75, no agreement 1.

**Reproduce.** `DROOT=<drocat>; PYTHONNOUSERSITE=1 PYTHONPATH="$DROOT/src:$DROOT:$DROOT/vispath-subproject/src" <env py> analysis/66_clock_conservation_heatmap.py`.

**Scope of this pass (2026-10-19).** Only the three per-volume transmitter pages
were rewritten and the shared transmitter page re-rendered (its storage key is
pinned). The conservation, colour-mixer and per-volume synapse pages were
restored to their prior bytes so their browser-saved settings keep loading;
their content is unchanged. The per-volume transmitter pages now fill each cell
with the dominant known transmitter (bodyId majority after dropping
unknown/unclear) and draw a **dotted** outline where the pair is not 100%
consistent (07's `consistent=False`): 40 FAFB, 0 MCNS, 26 BANC cells; BANC
DN2→DN2 is dominant glutamate plus a dot, while FAFB and MCNS remain unknown
with no dot. DROCAT `285a081` adds the per-cell outline dash; Chrome renders
40/0/26 dashed borders. Per-page storage keys changed because the encoding did.

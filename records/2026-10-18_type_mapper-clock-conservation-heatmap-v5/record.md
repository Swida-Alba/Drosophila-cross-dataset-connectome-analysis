# 66 — clock conservation + transmitter heatmaps  (2026-10-18)

**Question.** Render the conservation tiers and the transmitter agreement as connection heatmaps using DROCAT's new per-cell fill+outline API.
**Script.** `analysis/66_clock_conservation_heatmap.py`.
**Backend.** `vispath_pkg.VisualizePath(...).build_network().create_heatmap(cell_fill, cell_outline, fill_scale)` — the feature requested in `DROCAT_issue_heatmap_per_cell_style.md`, shipped in DROCAT `798c025d`.
**Why direct, not the analyzer producer:** `visualize_conserved_paths` styles only the all-3-conserved subset (every cell would be filled AND outlined); this builds the conserved/transmitter base from `64`/`65`'s tracked tables and supplies the maps itself.

**Figures.**
- conservation: `data/clock-network/figures/clock_conservation_heatmap_heatmap.html` — a normal value heatmap, colour = mean(FAFB, male-CNS) synapse count over the 174 conserved edges; **outline = also in BANC (117/174)**.
- transmitter: `data/clock-network/figures/clock_transmitter_heatmap_heatmap.html` — fill = transmitter status (agreeing 114 / disagreeing 22 / heterogeneous 38), outline = BANC agreed.

**Reproduce.** `DROOT=<drocat>; PYTHONNOUSERSITE=1 PYTHONPATH="$DROOT/src:$DROOT:$DROOT/vispath-subproject/src" <env py> analysis/66_clock_conservation_heatmap.py`.

# 132 — 31-type intra-clock network figures  (2026-10-27)

**Question.** What do the 31-type intra-clock direct network's three volumes look like as matrices, on the same visual basis as the 21-type per-volume pages?

**Pages.** `data/clock-network-31types/figures/`: for each volume a `clock_network_<ds>_heatmap.html` (31 x 31, white -> theme, 0-800) and a `clock_network_<ds>_transmitter_heatmap.html` (dominant known presynaptic NT, white -> NT ramps, dotted = not 100% consistent, baked BANC preset). See `figures/README.md`.

**Method.** Network pages read `131`'s type-edge tables. Transmitter pages map the 65 bodyId pass to the 31 labels and apply the same majority/100% rule as the 21-type pages; the derived per-edge NT table is `tables/07_nt_per_type_edge_<ds>.csv`.

**Transmitter tallies.** flywire_FAFB_v783: {'ACh': 50, 'Glut': 230, 'Ser': 32, 'unknown': 6, 'mixed': 1} (51 dotted); male-cns:v1.0: {'ACh': 93, 'Glut': 240, 'unknown': 6} (0 dotted); banc_v888: {'DA': 44, 'ACh': 31, 'Glut': 122, 'unknown': 3, 'GABA': 2, 'mixed': 3} (18 dotted).

**Scope.** Only the per-volume intra-clock pages are mirrored; the conservation/hemisphere/relay pages remain 21-type.

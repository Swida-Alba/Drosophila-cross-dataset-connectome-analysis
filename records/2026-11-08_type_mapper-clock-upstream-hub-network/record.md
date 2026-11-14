# 202 — FM-shared clock-upstream network  (2026-11-08)

**Question.** Which strict bilateral upstream edges of all clock
types are shared by FAFB and MCNS, and which does BANC support
directly at >=3 synapses?

**Result.** 132 FM-shared edges / 96 nodes (65 upstream types + 31 clock types); BANC direct support
85/132. BANC strict bilateral
support is narrower; the page uses direct support. The hub pages
for 5th-LNv+LNd and DN1pA remain as detail views.

**Method.** Edges are `03` strict bilateral type edges
(`bilateral_mode == single_neuron`) present in both FAFB and MCNS.
BANC support is DROCAT's direct connection fetch
(`_fetch_path_connections`, the query behind
`FindDirectConnections`) over mapped BANC source/clock bodyIds at
`min_synapse_num=3`. The page follows `clock-paths-32types`'
FMshared grammar and `docs/color_guide.md`: edge hue = presynaptic
NT consensus (>=2 volumes); solid = BANC direct, dashed = FM only;
partner nodes grey, clock nodes palette. Every edge hover carries,
per volume, the targets, synapses, adjusted ratio and **plain
connection ratio** — `conn` = edge mass / the post type's
threshold-free incoming mass; `adj` = the same mass / its >=3
incoming mass, so adj >= conn by construction (gated on all 132
FM edges, both volumes). **Default metric = adjusted ratio**: edge
width, the edge filter and the line opacity follow it, binned
1-5 % / 5-10 % / >10 %; synapse strength stays in the selector.

**Pages.** `data/clock-upstream-2hop/bilateral/network/figures/clock_upstream_FMshared_all_network.html`; `data/clock-upstream-2hop/bilateral/network/figures/clock_upstream_FMshared_5th-LNvLNv_network.html`; `data/clock-upstream-2hop/bilateral/network/figures/clock_upstream_FMshared_LNd_network.html`; `data/clock-upstream-2hop/bilateral/network/figures/clock_upstream_FMshared_DN1_network.html`; `data/clock-upstream-2hop/bilateral/network/figures/clock_upstream_FMshared_DN2_network.html`; `data/clock-upstream-2hop/bilateral/network/figures/clock_upstream_FMshared_APDN3_network.html`; `data/clock-upstream-2hop/bilateral/network/figures/clock_upstream_FMshared_CPDN3_network.html`; `data/clock-upstream-2hop/bilateral/network/figures/clock_upstream_FMshared_LPN_network.html`; `data/clock-upstream-2hop/bilateral/network/figures/clock_hub_upstream_FMshared_DN1pA_network.html`; `data/clock-upstream-2hop/bilateral/network/figures/clock_hub_upstream_FMshared_5thLNd_network.html`.

**Provenance.** DROCAT `f5afdd4e01497fdf37721fd811ede4a8a48c7cf3`,
dirty=False; script
`analysis/202_clock_upstream_hub_network.py`.

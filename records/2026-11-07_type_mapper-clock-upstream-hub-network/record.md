# 202 — FM-shared clock-upstream network  (2026-11-07)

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
partner nodes grey, clock nodes palette.

**Pages.** `data/clock-upstream-2hop/bilateral/network/figures/clock_upstream_FMshared_all_network.html`; `data/clock-upstream-2hop/bilateral/network/figures/clock_upstream_FMshared_5th-LNvLNv_network.html`; `data/clock-upstream-2hop/bilateral/network/figures/clock_upstream_FMshared_LNd_network.html`; `data/clock-upstream-2hop/bilateral/network/figures/clock_upstream_FMshared_DN1_network.html`; `data/clock-upstream-2hop/bilateral/network/figures/clock_upstream_FMshared_DN2_network.html`; `data/clock-upstream-2hop/bilateral/network/figures/clock_upstream_FMshared_APDN3_network.html`; `data/clock-upstream-2hop/bilateral/network/figures/clock_upstream_FMshared_CPDN3_network.html`; `data/clock-upstream-2hop/bilateral/network/figures/clock_upstream_FMshared_LPN_network.html`; `data/clock-upstream-2hop/bilateral/network/figures/clock_hub_upstream_FMshared_DN1pA_network.html`; `data/clock-upstream-2hop/bilateral/network/figures/clock_hub_upstream_FMshared_5thLNd_network.html`.

**Provenance.** DROCAT `84b5d0b2fc8f769cb9b37665cd4c5c26678c481c`,
dirty=False; script
`analysis/202_clock_upstream_hub_network.py`.

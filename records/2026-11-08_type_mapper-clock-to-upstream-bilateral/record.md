# 236 — clock -> 14 bilateral upstream (2026-11-08)

**Question.** Which clock types project to the 14 selected bilateral
upstream types, at the same >=3 / >1 % adjusted-ratio gate as the
upstream->clock lane, and does the *upstream* side receive that
feedback bilaterally (its L and R cells both get clock input)?

**Result.** FAFB 31 edges / 27 bilateral-receiving / 9 of 9 upstream types receive both sides; MCNS 27 edges / 26 bilateral-receiving / 8 of 8 upstream types receive both sides; BANC 20 edges / 13 bilateral-receiving / 5 of 6 upstream types receive both sides; FM-shared 21.

**Networks.** `figures/clock_to_upstream_FMshared_network.html` (reverse
only) and `figures/clock_upstream_combined_network.html` (feedforward 68
+ feedback 21 = 89 edges / 43 nodes). Every edge hover carries, per
volume, the synapse count, transmitter, plain connection ratio
(threshold-free post mass) and adjusted ratio (>=3 post mass; adj >=
conn by construction). The default metric is the adjusted ratio
(edge width, filter and opacity; bins 1-5 % / 5-10 % / >10 %). In the
combined page the upstream types that receive clock feedback (target
of a clock->upstream edge) are yellow: AVLP594, SLP270, SMP285, SMP509, SMP517, SMP523, SMP538, SMP582.

**Toolkit fix (DROCAT `b1174c7c`, 2026-11-08).** The embedded
Cytoscape projected an anchored edge's arrow from the node centers
while the line ran between manual rim endpoints, rotating the
arrowhead against its own line (up to 9.9°); the vendored bundle is
now patched at export to project from the manual endpoint (0° over
all edges). The geometry panel's X/Y fields are display seeds, not
live move commands, so a size edit no longer snaps a node back
after a drag/nudge/align. A later layout restore also keeps the
current **adj-ratio alpha**: the saved layout's synapse-count
`baseOpacity` is overridden by the page's `edge_alpha` after the
saved edge styles are applied (DROCAT `f5afdd4e`), so opacity and
the strength legend cannot disagree.

**Provenance.** DROCAT `f5afdd4e01497fdf37721fd811ede4a8a48c7cf3`, dirty=False; script `analysis/236_clock_to_upstream_bilateral.py`.

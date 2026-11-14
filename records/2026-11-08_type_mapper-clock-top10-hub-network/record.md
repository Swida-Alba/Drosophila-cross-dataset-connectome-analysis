# 205 — top-10 + hub upstream network  (2026-11-08)

**Question.** A focused FM-shared network: what do the top-10
upstream types by clock-target coverage plus the upstream sets of
5th-LNv+LNd_CRY+_ITP+ and DN1pA look like together?

**Result.** 14 upstream types → 27 clock types; 68 edges / 46 nodes; BANC direct 43/68. Hub additions outside the top-10: MeVPLo2, SMP285, SMP538, aMe12.

**Left/right concept page.** `18_top10_hub_lr_sides.csv` +
`clock_top10_hub_bilateral_sides_network.html` state the concept in
its simplest form — **one upstream node** (the 14 selected types)
feeding the **left clock** and the **right clock** — over their
strict bilateral cells and the 68 FM-shared edges only, so the two
edges add up to `41`'s bilateral mass. L total
3,648.0 vs R 3,833.5 FM-mean synapses; the per-type L/R totals correlate at
0.97 
— bilateral input is close to balanced type by type, and the
per-type split stays in `18`. Blue edge = left, red = right; the
first draft drew the 14 types individually, which does not fit one
page, so the page was collapsed to the single upstream node. dagre
spacing is re-set after render (nodeSep 60 / rankSep 170) because
vispath hardcodes 50/100, and gated.

**Node labels are ids (the user's ask).** The network page draws
`pre_key` / clock-type ids instead of the display names, because the
page's saved/loaded positions key on what it draws — with custom
labels a position file does not re-apply. The display names stay in
`14`/`15` and the heatmap row labels.

**Heatmaps.** `16_top10_hub_matrix.csv` +
`clock_top10_hub_FMshared_heatmap.html` stay the published
whole-type edge; `17_top10_hub_matrix_bilateral_cells.csv` +
`clock_top10_hub_bilateral_cells_heatmap.html` are the same 14 × 27
matrix over the strict bilateral cells only — 68 filled cells, 7,481.5 FM-mean synapses against the whole-type page's 8,122.0 —
which is the scope `231`'s summary folder reports.

**Method.** The node SET is the top-10 types of `13` plus each hub's
top-3 upstream types by FM-mean synapses into it — DN1pA,
5th-LNv + LNd_CRY+_ITP+ (ranked together) and s-CPDN3d1; the edge
set is every FM-shared edge of those types, no hub clipping. This
replaced the earlier every-type-with-a-hub-edge rule on 2026-11-05,
which swapped DNpe035 out for SMP538 on the same 41-node set, so the
saved arrangement still fits. Edges are strict bilateral edges
present in both FAFB and MCNS.
Edge hue = presynaptic NT consensus from `docs/color_guide.md`; all
edges solid (FM-shared only, no BANC); hover carries per-volume
targets, synapses, plain connection ratio and adjusted ratio. The
default metric is the adjusted ratio (width, filter and opacity;
bins 1-5 % / 5-10 % / >10 %); synapse strength stays in the selector.
Heatmap uses the
clock-network-32types multi-colormap pattern: one NT ramp per
transmitter (saved ACh/Glut ramps, otherwise white→NT hue), shade =
synapses on a shared 0–800 domain; dark outline = BANC direct.

**Pages.** `data/clock-upstream-2hop/bilateral/top10_hub/figures/clock_top10_hub_FMshared_network.html`; heatmap
`data/clock-upstream-2hop/bilateral/top10_hub/figures/clock_top10_hub_FMshared_heatmap.html`.

**Toolkit fix (DROCAT `b1174c7c`, 2026-11-08).** The embedded
Cytoscape projected an anchored edge's arrow from the node centers
while the line ran between manual rim endpoints, rotating the
arrowhead against its own line (up to 9.9°); the vendored bundle is
now patched at export to project from the manual endpoint (0° over
all 68 edges). The geometry panel's X/Y fields are display seeds,
not live move commands, so a size edit no longer snaps a node back
after a drag/nudge/align. A later layout restore also keeps the
current **adj-ratio alpha**: the saved layout's synapse-count
`baseOpacity` is overridden by the page's `edge_alpha` after the
saved edge styles are applied (DROCAT `f5afdd4e`), so opacity and
the strength legend cannot disagree.

**Provenance.** DROCAT `f5afdd4e01497fdf37721fd811ede4a8a48c7cf3`,
dirty=False; script
`analysis/205_clock_top10_hub_network.py`.

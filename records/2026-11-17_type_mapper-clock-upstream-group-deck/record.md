# 221 — upstream group deck (2026-11-17)

**Result.**
1. Bilateral clock upstream — the 4 groups, front & bottom, one panel per volume
2. All 14 upstream types together — front, bottom, left views
3. DN1pA + 5th-LNv + LNd_CRY+_ITP+ + s-CPDN3d1 (1/2) — 8 types, front & bottom
4. s-CPDN3d1 + Other clock (2/2) — 6 types, front & bottom
5. Top-10 + hub bilateral upstream — cells per volume
6. Bilateral clock upstream — the 4 groups, front & bottom, full mesh crop
7. DN1pA + 5th-LNv + LNd_CRY+_ITP+ + s-CPDN3d1 (1/2) — 8 types, front & bottom, mesh
8. s-CPDN3d1 + Other clock (2/2) — 6 types, front & bottom, mesh
9. FM-shared upstream > 500 mean clock synapses — 12 types, front & bottom
10. 500-synapse upstream (1/2) — 8 types, front & bottom
11. 500-synapse upstream (2/2) — 4 types, front & bottom
12. FM-shared upstream > 500 — cells per volume
13. FM-shared upstream > 500 — 12 types, front & bottom, full mesh
14. 500-synapse upstream mesh (1/2) — 8 types, front & bottom
15. 500-synapse upstream mesh (2/2) — 4 types, front & bottom
16. FM-shared upstream > 500 — the 4 groups, front & bottom, one panel per volume
17. DN1pA + s-CPDN3d1 + LNv/LNd trio (1/2) — 8 types, front & bottom
18. Other clock (2/2) — 4 types, front & bottom
19. FM-shared upstream > 500 — cells per volume, by group
20. FM-shared upstream > 500 — the 4 groups, front & bottom, full mesh crop
21. DN1pA + s-CPDN3d1 + LNv/LNd trio (1/2) — 8 types, front & bottom, mesh
22. Other clock (2/2) — 4 types, front & bottom, mesh
23. FM-shared upstream > 300 mean clock synapses — 20 types, front & bottom
24. 300-synapse upstream (1/3) — 8 types, front & bottom
25. 300-synapse upstream (2/3) — 8 types, front & bottom
26. 300-synapse upstream (3/3) — 4 types, front & bottom
27. FM-shared upstream > 300 — cells per volume
28. FM-shared upstream > 300 — 20 types, front & bottom, full mesh
29. 300-synapse upstream mesh (1/3) — 8 types, front & bottom
30. 300-synapse upstream mesh (2/3) — 8 types, front & bottom
31. 300-synapse upstream mesh (3/3) — 4 types, front & bottom
32. FM-shared upstream > 300 — the 4 groups, front & bottom, full mesh crop

901 crops over 32 A4 portrait pages (309 + 148 in the 500 section + 184 in the 500 group section + 236 in the 300 section + 24 in the 300 group page); 0 cells touch the render frame ([]).

**Two crop schemes.** Pages 1-4 are the ink-fitted skeleton crops; pages 6-8 copy the group overview and every per-type page cropped to the FULL MESH silhouette plus a 2 % pad instead, so the whole brain — and the nerve cord where it renders — sits inside the panel with a margin, and nothing a cell reaches can fall outside its frame. The median-excess ink term widened 115 of 159 skeleton boxes. `27`'s `box_strong_ink_only`, `widened_px_w` and `widened_px_h` columns carry the before/after box of every row.

**Why the mesh box changed.** Its old box was `05.content_bbox`, which thresholds a LUMINANCE difference; the pale blue/green/orange mesh edge falls under that threshold and was cut — FAFB front lost 164 px off the right edge (2116 vs the mask's 2280), MCNS front 41 px off the left (1173 vs 1132), FAFB bottom 27 px off the right (2354 vs 2381), BANC bottom 16 px off the bottom (1532 vs 1548), MCNS bottom 7 px (1498 vs 1505). The mesh pages therefore looked truncated. The box is now `50`'s 3..90 off-white template mask, unioned with the cell's own ink and padded 2 % of the 3200x1800 source (64 px across, 36 px down), so the silhouette is complete and inside the panel.

**VNC scope on the mesh pages.** The nerve-cord mesh is drawn only where an AN*/DN* upstream cell is plotted: per-type rows DNpe053 and AN05B101, and the s-CPDN3d1 and Other-clock group rows (their members DNpe053 / AN05B101). Every other mesh plot uses `220`'s brain-only `type_profiles_brain` (`vnc_mesh=False`), so the brain fills the panel instead of a cord the cell never enters; the DN1pA and 5th-LNv group rows are brain-only too. A group composite takes ONE scene for all its members (mixing the two would mix two camera fits), which is why the whole s-CPDN3d1 / Other-clock panel keeps the VNC. Skeleton pages, including their group composites, still use the VNC profiles.

**500-synapse section (pages 9-15).** The 12 FM-shared upstream
types with `synapses_fm_mean > 500` (SMP082, SMP517, aMe4, SLP270,
SMP523, SMP509, MeVPaMe1, aMe12, MeVPMe12, AN05B101, DNpe053,
AVLP594) form a second section: page 9 all 12 front+bottom, pages
10-11 the per-type rows (8 + 4), page 12 the counts, then pages
13-15 the same three pages as full-mesh crops. Row notes carry the
FM-mean synapses and the published coverage rank; `†` marks the
three types not in the shipped 14 (aMe4, MeVPaMe1, MeVPMe12). The
mesh pages draw the VNC only for AN05B101/DNpe053. The 12 types are
58 FM-shared edges / 27 clock types / 56 F + 52 M + 24 B strict
cells; their profiles are `selection_500/scenes/` (259).

**500-synapse hub groups (pages 16-22).** The 12
types are regrouped in the user's order — DN1pA, s-CPDN3d1, the
5th-LNv / LNd_CRY+_ITP+ / l-LNv trio, and Other — and drawn in the
14-type group grammar: one composite panel per group per volume
(front + bottom), the per-type rows inside the groups (8 + 4), a
counts page with a subtotal per group, then the same three pages
as full-mesh crops. DN1pA = SLP270, SMP523; s-CPDN3d1 = DNpe053,
SMP082, SMP517; the LNv/LNd trio = aMe4, MeVPMe12, aMe12; Other =
SMP509, AVLP594, AN05B101, MeVPaMe1. SMP523 reaches DN1pA and
s-CPDN3d1 and joins DN1pA (first listed). The group mesh composites
keep one camera each: s-CPDN3d1 and Other use the VNC profiles
(DNpe053 / AN05B101), the other two are brain-only.

**300-synapse section (pages 23-31).** The same
flat pages for the 20 types above 300 FM-mean synapses: all-20
overview, per-type rows in three pages (8 + 8 + 4), counts, then
the same pages as full-mesh crops. The membership gate re-checks
every plotted cell against `01_bilateral_neurons`: 92 FAFB + 96
MCNS + 41 BANC, all strict-bilateral (a cell with only unilateral
clock projection is not plotted). `†` marks the nine types outside
the shipped 14.

**300-synapse group page (page 32).** The
same four groups as the 500 section (DN1pA, s-CPDN3d1, 5th-LNv +
LNd_CRY+_ITP+ + l-LNv, Other) as full-mesh composites, front and
bottom. The 20 types are assigned to the first hub they reach;
each group uses one camera, VNC for s-CPDN3d1 and Other (DNpe053 /
AN05B101), brain-only for DN1pA and the LNv/LNd trio.

**Why the skeleton box changed.** `MCNS/AN05B101`'s ink reaches further than the strong `dev > 90` skeleton box — front: ink rows 544-1142 in crop rows 508-1178, where the strong-ink-only box stopped at 1177; bottom: ink rows 374-1111 in crop rows 338-1147, where the strong-ink-only box stopped at 1146; left: ink rows 611-1148 in crop rows 575-1184, where the strong-ink-only box stopped at 1184 — so its faint terminal twigs, which the old cut dropped, are now inside the frame.

**Group row labels.** Each group row names the types it plots, in `24`'s order, under the view note — DN1pA: SLP270, SMP523, SMP582, PRW041, SMP285; 5th-LNv + LNd_CRY+_ITP+: MeVPLo2, aMe12; s-CPDN3d1: SMP082, SMP517, DNpe053, SMP538; Other clock: SMP509, AVLP594, AN05B101. The row label is `23`'s group title with its trailing ` upstream` dropped (the page title says it once for every row), because the **bold** face the slide actually uses wraps the long string to two lines and the block then overruns its box; `gate_label_fit` measures that bold face and refuses the overflow, and `gate_head_fit` holds the page header above the volume column titles. `preview_page` draws the same wrapped lines, so the PNG proves what the slide shows — a python-pptx text box does not clip.

**Colour.** One hue per type (`24.type_color`), not one per group: every type is rendered as its own layer and the group and all-types panels are per-pixel darker-tube picks (the darkest-luminance render wins), so a panel holding several types separates cell by cell, a type keeps its hue in every panel, and overlapping arbors keep one type's hue instead of a per-channel blend. vispath's `per_neuron` mode is deliberately unused — it assigns colours in its own row order, which scrambles the types. The palette is chosen for separation and gated in `219` (within-group CIE76 dE >= 45; deck-wide >= 25); the floors as measured are in `219`'s record and `groups/README.md`. Page 1 writes each type name in its own hue, and page 2 carries the same 14-name key in colour.

**Provenance.** DROCAT `ba000de75ca41d3d88c401ec31edaad9ad5ba807`, dirty=False;
script `analysis/221_upstream_group_deck.py`.

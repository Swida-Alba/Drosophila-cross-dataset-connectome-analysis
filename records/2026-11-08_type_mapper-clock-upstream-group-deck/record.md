# 221 — upstream group deck (2026-11-08)

**Result.**
1. Bilateral clock upstream — the 4 groups, front & bottom, one panel per volume
2. All 14 upstream types together — front, bottom, left views
3. DN1pA + 5th-LNv + LNd_CRY+_ITP+ + s-CPDN3d1 (1/2) — 8 types, front & bottom
4. s-CPDN3d1 + Other clock (2/2) — 6 types, front & bottom
5. Top-10 + hub bilateral upstream — cells per volume
6. Bilateral clock upstream — the 4 groups, front & bottom, full mesh crop
7. DN1pA + 5th-LNv + LNd_CRY+_ITP+ + s-CPDN3d1 (1/2) — 8 types, front & bottom, mesh
8. s-CPDN3d1 + Other clock (2/2) — 6 types, front & bottom, mesh

309 crops over 8 A4 portrait pages; 0 cells touch the render frame ([]).

**Two crop schemes.** Pages 1-4 are the ink-fitted skeleton crops; pages 6-8 copy the group overview and every per-type page cropped to the FULL MESH silhouette plus a 2 % pad instead, so the whole brain — and the nerve cord where it renders — sits inside the panel with a margin, and nothing a cell reaches can fall outside its frame. The median-excess ink term widened 115 of 159 skeleton boxes. `27`'s `box_strong_ink_only`, `widened_px_w` and `widened_px_h` columns carry the before/after box of every row.

**Why the mesh box changed.** Its old box was `05.content_bbox`, which thresholds a LUMINANCE difference; the pale blue/green/orange mesh edge falls under that threshold and was cut — FAFB front lost 164 px off the right edge (2116 vs the mask's 2280), MCNS front 41 px off the left (1173 vs 1132), FAFB bottom 27 px off the right (2354 vs 2381), BANC bottom 16 px off the bottom (1532 vs 1548), MCNS bottom 7 px (1498 vs 1505). The mesh pages therefore looked truncated. The box is now `50`'s 3..90 off-white template mask, unioned with the cell's own ink and padded 2 % of the 3200x1800 source (64 px across, 36 px down), so the silhouette is complete and inside the panel.

**VNC scope on the mesh pages.** The nerve-cord mesh is drawn only where an AN*/DN* upstream cell is plotted: per-type rows DNpe053 and AN05B101, and the s-CPDN3d1 and Other-clock group rows (their members DNpe053 / AN05B101). Every other mesh plot uses `220`'s brain-only `type_profiles_brain` (`vnc_mesh=False`), so the brain fills the panel instead of a cord the cell never enters; the DN1pA and 5th-LNv group rows are brain-only too. A group composite takes ONE scene for all its members (mixing the two would mix two camera fits), which is why the whole s-CPDN3d1 / Other-clock panel keeps the VNC. Skeleton pages, including their group composites, still use the VNC profiles.

**Why the skeleton box changed.** `MCNS/AN05B101`'s ink reaches further than the strong `dev > 90` skeleton box — front: ink rows 544-1142 in crop rows 508-1178, where the strong-ink-only box stopped at 1177; bottom: ink rows 374-1111 in crop rows 338-1147, where the strong-ink-only box stopped at 1146; left: ink rows 611-1148 in crop rows 575-1184, where the strong-ink-only box stopped at 1184 — so its faint terminal twigs, which the old cut dropped, are now inside the frame.

**Group row labels.** Each group row names the types it plots, in `24`'s order, under the view note — DN1pA: SLP270, SMP523, SMP582, PRW041, SMP285; 5th-LNv + LNd_CRY+_ITP+: MeVPLo2, aMe12; s-CPDN3d1: SMP082, SMP517, DNpe053, SMP538; Other clock: SMP509, AVLP594, AN05B101. The row label is `23`'s group title with its trailing ` upstream` dropped (the page title says it once for every row), because the **bold** face the slide actually uses wraps the long string to two lines and the block then overruns its box; `gate_label_fit` measures that bold face and refuses the overflow, and `gate_head_fit` holds the page header above the volume column titles. `preview_page` draws the same wrapped lines, so the PNG proves what the slide shows — a python-pptx text box does not clip.

**Colour.** One hue per type (`24.type_color`), not one per group: every type is rendered as its own layer and the group and all-types panels are per-pixel darker-tube picks (the darkest-luminance render wins), so a panel holding several types separates cell by cell, a type keeps its hue in every panel, and overlapping arbors keep one type's hue instead of a per-channel blend. vispath's `per_neuron` mode is deliberately unused — it assigns colours in its own row order, which scrambles the types. The palette is chosen for separation and gated in `219` (within-group CIE76 dE >= 45; deck-wide >= 25); the floors as measured are in `219`'s record and `groups/README.md`. Page 1 writes each type name in its own hue, and page 2 carries the same 14-name key in colour.

**Provenance.** DROCAT `84b5d0b2fc8f769cb9b37665cd4c5c26678c481c`, dirty=False;
script `analysis/221_upstream_group_deck.py`.

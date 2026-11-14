# 221 — upstream group deck (2026-11-05)

**Result.**
1. Bilateral clock upstream — the 4 groups, front & bottom, one panel per volume
2. All 14 upstream types together — front, bottom, left views
3. DN1pA + 5th-LNv + LNd_CRY+_ITP+ + s-CPDN3d1 (1/2) — 8 types, front & bottom
4. s-CPDN3d1 + Other clock (2/2) — 6 types, front & bottom
5. Top-10 + hub bilateral upstream — cells per volume
6. Bilateral clock upstream — the 4 groups, front & bottom, full mesh crop
7. DN1pA + 5th-LNv + LNd_CRY+_ITP+ + s-CPDN3d1 (1/2) — 8 types, front & bottom, mesh
8. s-CPDN3d1 + Other clock (2/2) — 6 types, front & bottom, mesh

209 crops over 8 A4 portrait pages; 0 cells touch the render frame ([]).

**Two crop schemes.** Pages 1-4 are the ink-fitted skeleton crops; pages 6-8 copy the group overview and every per-type page cropped to the FULL MESH box instead, so nothing a cell reaches can fall outside its frame. The median-excess ink term widened 101 of 109 skeleton boxes. `27`'s `box_strong_ink_only`, `widened_px_w` and `widened_px_h` columns carry the before/after box of every row.

**Why the skeleton box changed.** `MCNS/AN05B101`'s ink reaches further than the strong `dev > 90` skeleton box — front: ink rows 544-1142 in crop rows 508-1178, where the strong-ink-only box stopped at 1176; bottom: ink rows 374-1111 in crop rows 338-1147, where the strong-ink-only box stopped at 1109 — so its faint terminal twigs, which the old cut dropped, are now inside the frame.

**Group row labels.** Each group row names the types it plots, in `24`'s order, under the view note — DN1pA: SLP270, SMP523, SMP582, PRW041, SMP285; 5th-LNv + LNd_CRY+_ITP+: MeVPLo2, aMe12; s-CPDN3d1: SMP082, SMP517, DNpe053, SMP538; Other clock: SMP509, AVLP594, AN05B101. The row label is `23`'s group title with its trailing ` upstream` dropped (the page title says it once for every row), because the **bold** face the slide actually uses wraps the long string to two lines and the block then overruns its box; `gate_label_fit` measures that bold face and refuses the overflow, and `gate_head_fit` holds the page header above the volume column titles. `preview_page` draws the same wrapped lines, so the PNG proves what the slide shows — a python-pptx text box does not clip.

**Provenance.** DROCAT `e83097109a5976fc45406ad6981ff9b4b44a5e10`, dirty=False;
script `analysis/221_upstream_group_deck.py`.

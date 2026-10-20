# 76 — bodyId coverage heatmap pages  (2026-10-20)

**Question.** Of each clock type's neurons, what share actually takes part in a given type-edge — as the sender (presynaptic coverage) or the receiver (postsynaptic coverage) — per volume and averaged over the three volumes?

**Script.** `analysis/76_clock_coverage_heatmaps.py` — a read-only re-shape of `74`'s tracked bodyId pair tables against the LabelMapper rosters, drawn through vispath's heatmap API; no backend call.
**Definitions.** Presynaptic coverage of cell A→B = distinct `bodyId_pre` in that pair / |A in the volume| × 100; postsynaptic = distinct `bodyId_post` / |B| × 100. The floor is `74`'s ≥3. The average is the elementwise mean over the three volumes, a volume without the pair contributing 0; cells absent in all three stay white. Absent is never drawn as 0.

**Autapses excluded, with the raw data audited (user, 2026-10-20).** Coverage counts connections between DISTINCT neurons. The raw caches show why this is a like-for-like basis: FAFB has **0** autapse rows at any weight, male-CNS 122 (none among the clock population, so none at ≥3), and BANC 119,504 (174 among its clock pairs, 6 of them l-LNv→l-LNv worth 204 synapses). Excluding them changes BANC alone: its five autapse-only self-cells (5th-LNv→5th-LNv, DN1pA→DN1pA, DN1pE→DN1pE, l-LNv→l-LNv, s-CPDN3E→s-CPDN3E) leave the pages, so BANC has **144** cells — its connection table of 149 minus exactly those five (gated: table = page + autapse-only cells). The average's classes then match the Paths-basis conservation page on all 256 cells (gated): l-LNv→l-LNv reads *shared* there and here.

**Values (filled cells; min / median / max).** FAFB pre — 208 cells, 2.6 / 50.0 / 100.0 (min / median / max %); FAFB post — 208 cells, 2.7 / 50.0 / 100.0 (min / median / max %); MCNS pre — 207 cells, 2.6 / 50.0 / 100.0 (min / median / max %); MCNS post — 207 cells, 2.7 / 50.0 / 100.0 (min / median / max %); BANC pre — 144 cells, 2.9 / 31.2 / 100.0 (min / median / max %); BANC post — 144 cells, 2.9 / 25.0 / 100.0 (min / median / max %); average pre — 256 cells, 1.4 / 22.7 / 100.0 (min / median / max %); average post — 256 cells, 0.9 / 23.2 / 100.0 (min / median / max %).

**Colouring.** Each volume page ramps white → that volume's brain-mesh hue (`04`, imported), pinned 0–100 % so shades compare across volumes. The average follows `clock_conservation_heatmap_heatmap.html`: the fill class is how many volumes carry the pair (**Greys 1 / Greens 2 / Oranges 3**, white none) on the same sampled 6-stop ramps pinned white at 0, and the shade inside a class is the average coverage.

**Labels (user, 2026-10-20).** Show Values prints one decimal, except exactly 100 which prints `100`; zero is seeded into the page's ignore list, so absent cells stay unlabelled (DROCAT `cell_value_decimals` / `cell_value_ignore`). Plate order on both axes, clustering off.

**Deliverables.** `data/clock-network/figures/coverage/`: eight vispath HTML pages (`clock_{presynaptic,postsynaptic}_coverage_{FAFB,MCNS,BANC,average}` + `_heatmap.html`) and `coverage_manifest.json` with the input digests, the definitions, the class ramps and the per-page values. The matplotlib PNG/SVG of v1 are retired.

**Basis.** The coverage is Network-tab bodyId data (`74`). The conservation heatmap's cell weights are Paths-basis (`64`); its colouring is reused here, its values are not. With autapses excluded on both sides the class agrees on all 256 cells (gated), and each volume's connection table equals its coverage cells plus exactly its autapse-only cells.

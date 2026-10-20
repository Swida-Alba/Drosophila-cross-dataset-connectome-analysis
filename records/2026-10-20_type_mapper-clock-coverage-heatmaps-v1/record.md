# 76 — bodyId coverage heatmaps  (2026-10-20)

**Question.** Of each clock type's neurons, what share actually takes part in a given type-edge — as the sender (presynaptic coverage) or the receiver (postsynaptic coverage) — per volume and averaged over the three volumes?

**Script.** `analysis/76_clock_coverage_heatmaps.py` — a read-only re-shape of `74`'s tracked bodyId pair tables against the LabelMapper rosters; no backend call.
**Definitions.** Presynaptic coverage of cell A→B = distinct `bodyId_pre` in that pair / |A in the volume| × 100; postsynaptic = distinct `bodyId_post` / |B| × 100. The floor is `74`'s ≥3. The average is the elementwise mean over the three volumes, a volume without the pair contributing 0; cells absent in all three stay blank. Absent is never drawn as 0. Autapses are included (BANC only, stated on its pages).

**Values (filled cells; min / median / max).** FAFB pre — 208 cells, 2.6 / 50.0 / 100.0 (min / median / max %); FAFB post — 208 cells, 2.7 / 50.0 / 100.0 (min / median / max %); MCNS pre — 207 cells, 2.6 / 50.0 / 100.0 (min / median / max %); MCNS post — 207 cells, 2.7 / 50.0 / 100.0 (min / median / max %); BANC pre — 149 cells, 2.9 / 50.0 / 100.0 (min / median / max %); BANC post — 149 cells, 2.9 / 33.3 / 100.0 (min / median / max %); average pre — 256 cells, 1.4 / 25.0 / 100.0 (min / median / max %); average post — 256 cells, 0.9 / 25.0 / 100.0 (min / median / max %).

**Formatting (user, 2026-10-20).** Cell labels carry one decimal, except exactly 100 which prints `100`; empty cells print nothing. Plate order on both axes, x labels vertical, no tick marks or spines, colour scale pinned 0–100 % on every page so shades compare across volumes.

**Colour.** Each volume ramps white → its brain-mesh hue (`04`), imported; the three-volume average ramps white → charcoal `#3A3A3A` so a summary page cannot be read as a volume. Arial, editable SVG text (`svg.fonttype='none'`), transparent 300-dpi PNG, per the lab's `/Users/apple/Desktop/Learning_Memory/Tmaze_LM_codes/SWARM_BAR_PLOT_SPEC.md`.

**Deliverables.** `data/profiling_and_comparison/figures/coverage/` (git-ignored folder, force-added): eight PNG + eight SVG pages (`clock_{presynaptic,postsynaptic}_coverage_{FAFB,MCNS,BANC,average}`) and `coverage_manifest.json` with the input digests, the definitions and the per-page value ranges.

**Basis.** The coverage is Network-tab bodyId data (`74`). The conservation heatmap's cell weights are Paths-basis (`64`); the two agree cell for cell on FAFB and male-CNS but differ on 21 of the 256 union cells at BANC, so these pages stand on the Network basis and are not a decomposition of that page's shading.

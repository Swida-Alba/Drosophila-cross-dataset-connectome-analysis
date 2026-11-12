# 149/150 — FMshared BANC-supported heatmaps brought to BANC-free parity  (2026-11-12)

**Question.** The user asked to "update the heatmaps of FM shared with BANC supported" and chose **full parity with the BANC-free family**: every `FMshared_BANCsupported` heatmap adopts the current `FMshared_noBANC` display conventions while **keeping the BANC Greens/Oranges support classes and the transmitter outlines**. A follow-up reinforced that **0 / none cells paint RGB 250,250,250**.

**Scripts.** `analysis/149_clock_32types_fmshared.py --stamp v2` (matrices, hemi, io, relay) then `analysis/150_clock_32types_fmshared_coverage.py --stamp v3` (coverage). 149 now lazily loads 160 (`_h()`) for its shared page helpers — never at module top, because 160 loads 149 at its top and a top-level import would recurse; the fresh 149 instance 160 loads does not call `_h()`, and 160's `CLASSES` rewrite lands on that fresh instance, leaving this module's BANC classes intact.

**What changed (display parity).**
- **Empty cells 250,250,250.** Every fill scale is passed through `160._warm`, so the zero/none cells (and the white first stop of each ramp) paint `#FAFAFA`; the plot background stays default white (no grey rim).
- **Dashed group separators + top-down rows + exact cell-edge ranges + no outer frame**, via `160.apply_group_separators` on every `*_heatmap.html` (31 pages: 7 main + 12 accessories + 12 coverage).
- **Scale defaults:** the three connection-coverage pages open **linear**, the mean bodyId-pair-strength **average** opens **Log₁₀**, everything else √ (`160.apply_scale_default`).
- **Per-dataset accessories (12 new pages):** FAFB and MCNS companion pages on the same rows/columns in the volume's theme **darkened 20 % HSL lightness** (FAFB `#D76500`, MCNS `#195F90`): class matrix, both hemisphere heatmaps, both I/O heatmaps (same top-100 rows) and both transmitter pages. 149 writes its own accessory renderers (truthful labels, no "BANC not consulted"); the coverage per-volume pages (150) were recoloured to the same darkened hues.
- **Transmitter display:** shade / cell values / colour bars are the FAFB+MCNS mean **adjusted ratio as one-decimal percentage numbers on 0–20 % bars** (`CELL_VALUE_DECIMALS = 1`), and every transmitter ramps **250,250,250 → its article NT colour** (`160._transmitter_scale`, article overrides dopamine `#B41E1E` / serotonin `#B414B4` via `86.apply_nt_palette`). The earlier custom ACh/Glut two-point ramps are gone.

**What was kept (BANC-specific).** Greens = BANC supported / Oranges = FAFB+MCNS only on the class, hemisphere, I/O and coverage-average pages; the transmitter page keeps the **FAFB+MCNS agreement identity** (a disagreement/unknown is grey `no agreement`) and **outlines every BANC-supported edge except the grey cells** (128 outlined). BANC support remains annotation only — never folded into a value.

**Counts (unchanged by the display change).** Type edges **264** (155 BANC supported / 109 FM-only); hemisphere **140 ipsi / 43 contra** (52 / 23 BANC); transmitter consensus glutamate **177** / acetylcholine **43** / no agreement **44**, **128 outlined**; accessories FAFB Ser 21 / Glut 197 / ACh 43 / unknown 3, MCNS ACh 83 / Glut 179 / unknown 2. I/O accessory domains re-derived per volume (input FAFB 0–675).

**Fix.** 150 failed standalone with `ModuleNotFoundError: vispath_pkg` because it loads `m76` (which imports vispath) before `m149` adds `be.VISPATH` to `sys.path`; added `sys.path.insert(0, str(be.VISPATH))` after `be.use_drocat()`, mirroring 149.

**Gates.** 149 manifest gates green (264 FM edges, 155 BANC); 150 "ALL GATES GREEN" (264 cells, coverage in [0,100], twelve pages). Verified in-page: ramps start `#fafafa`, transmitter `CELL_VALUE_DECIMALS=1` + range [0,20] + outline map, separators injected on all 31 pages, coverage connection linear / strength-average log10, per-volume coverage ramps `#fafafa→#D76500` / `#fafafa→#195F90`. Headless-Chrome screenshots of the transmitter, class and coverage-connection pages confirm top-down rows, dashed separators, percent values and 250 empty cells.

**Outputs.** `data/clock-network-32types/FMshared_BANCsupported/` (31 heatmaps + networks + `manifest.json`) and `coverage/` (12 pages + `coverage_manifest.json`). Coverage record: `records/2026-11-12_type_mapper-clock-network-32types-fmshared-coverage-v3/`.

**Next.** None required; the BANC-supported and BANC-free families now share one display grammar.
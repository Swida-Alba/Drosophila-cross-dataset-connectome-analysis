# 30 — annotation tiers plate

- **Run**: 2026-10-11 00:26, `analysis/30_annotation_tiers_plate.py --stamp bt1-banc03` — the page builder for `31`'s tier ladders.
- **Question**: every row of BANC's 12-row and male-CNS's 4-row tier CSV gets one panel — and having replaced the breakdown pages, does the ladder leave anything that cannot honestly be drawn as neurons at all?
- **Replaces**: the two pages built from `29`'s breakdown tables are dropped by their exact titles through `28`'s own `drop_pages`, after the new pages are appended — the breakdown CSVs stay published as data, only their plate is superseded. Measured this run: {"dropped": [], "already_absent": ["BANC annotation breakdown: every count of 29 as one panel", "male-CNS annotation breakdown: every count of 29 as one panel"], "ambiguous_titles": []} — a re-run reports `already_absent`, because the pages left in the first run; the deck bytes that still hold them are the pre-edit copy that run archived under `archive/<date>_superseded/<HHMMSS>/figures/`,- **Datasets / versions**: `banc_v888`, `male-cns:v1.0`; renders through `08.render_panel` at viewport 1600x900 scale 2, alpha graded by group size {"n>=100": 0.2, "n>=20": 0.45, "n>=0": 0.7}, tube mode, native brain mesh at `04`'s per-volume alpha (`04.mesh_alpha_for(dataset)`: 0.02, BANC 0.03) with the volume's own hue.
- **Template**: the deck's grid page 'Nine population snapshots: three bases, three volumes, one scale' measured out of the file — panels {"MCNS": [35.25, 20.49], "FAFB": [41.23, 20.49], "BANC": [49.45, 17.06]} mm, gutter 3.19 mm, caption 6.0 mm, block starting at 55.84 mm and 132.32 mm wide. Nothing about that is retyped here.
- **Inputs by digest**: `data/clock_native_and_mapper/BANC_annotation_tiers.csv` `cc6d5e84355b…`; `data/clock_native_and_mapper/MCNS_annotation_tiers.csv` `cb1f7e73f131…`; `data/processed/type_mapper-annotation_tier_sets.json` `316fb6e0edfd…`

## Result

| volume | rows | reused deck panels | panels from new scenes (scenes drawn) | diagrams | grid | panel mm | scale vs page 4 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BANC | 12 | 6 | 5 (5 scenes) | 1 | 2 x 6 | 91.41 x 31.53 | 1.849x |
| MCNS | 4 | 2 | 2 (2 scenes) | 0 | 2 x 2 | 91.41 x 53.13 | 2.593x |

Partitions as the page holds them (each must sum to the population, gated before any rendering): {"BANC": {"admission": [82, 80, 51, 0], "granularity": [66, 14, 127, 6]}, "MCNS": {"tiers": [52, 152, 15]}}. Every row that names neurons is drawn as those neurons; equal sets share one scene, so `scene rows` can exceed `scenes` -- planning census {"BANC": {"entries": 12, "reused": 6, "scene_rows": 5, "scenes": 5, "draws": 240, "diagram": 1}, "MCNS": {"entries": 4, "reused": 2, "scene_rows": 2, "scenes": 2, "draws": 16, "diagram": 0}}, final {"BANC": {"reused": 6, "rendered": 5, "diagram": 1}, "MCNS": {"reused": 2, "rendered": 2, "diagram": 0}}. Under `31` exactly ONE row has no neurons to draw.

Deck pages: {"BANC": {"grid": {"bottom_mm": 261.71, "cols": 2, "h_mm": 31.53, "rows": 6, "scale_vs_page4": 1.849, "w_mm": 91.41}, "kinds": {"diagram": 1, "rendered": 5, "reused": 6}, "page": 7, "page4_panel_mm": [49.45, 17.06], "panel_mm": [91.41, 31.53], "panels": 12, "pictures": 12, "replaced": false}, "MCNS": {"grid": {"bottom_mm": 144.76, "cols": 2, "h_mm": 53.13, "rows": 2, "scale_vs_page4": 2.593, "w_mm": 91.41}, "kinds": {"diagram": 0, "rendered": 2, "reused": 2}, "page": 8, "page4_panel_mm": [35.25, 20.49], "panel_mm": [91.41, 53.13], "panels": 4, "pictures": 4, "replaced": false}}
Previews: {"BANC": "figures/type_mapper-clock_profile_plate/7.png", "MCNS": "figures/type_mapper-clock_profile_plate/8.png"}
Shared crop boxes: {"BANC": [781, 618, 2343, 1156], "MCNS": [966, 518, 2236, 1256]}

## Why a panel is reused, rendered or diagrammed
- **Reused** means the row's bodyId set is *exactly* one of the sets `08`/`13` already plated, matched against their own membership CSVs. A name that looks equivalent with a different set reuses nothing — it renders. The tier ladder reuses more than the breakdown did because its `t0`/`t1` rows ARE `08`'s populations under the ladder's names (Class = A, DN3 = C, the union = A ∪ C, and the three admission cells), and male-CNS's typed and map-claimed tiers are `13`'s M and B − M.
- **Rendered** is every remaining row -- including the overlapping `t0` counts, which `29`'s page could only bar: a tier row names neurons, so it gets a picture of them, and the caption's second line says which partition it belongs to (or `not a partition row`) so an overlapping count cannot be read as disjoint.
- **Diagrammed** is the one 0-count row, BANC's `neither`: drawn as an empty marked panel, not skipped, because that zero is the finding -- the two admission columns cover the 213 between them.

## Decisions
- One page per volume, and with 12 and 4 rows instead of 49 and 24 the grid can go much larger than page 4's panel: the grid is solved for the largest uniform panel that fits, the **aspect is page 4's exactly**, and the resulting factor is printed on the page itself rather than buried in a manifest.
- All image panels on a page crop through **one shared box**, and every raw must be the same viewport size, or the run refuses — otherwise two panels on the same page would show the same arbor at two scales.
- The two pages are owned by exact title through `08.own_slide`, so a re-run replaces them in place rather than stacking. The superseded pages are dropped **after** the append: `add_slide` then cannot be handed a partname a dropped page still owns (`08.own_slide`'s docstring is that measured failure), and the post-save gate is `before - dropped + appended` pages with no superseded title surviving. `28`'s page-set guard was asked through its own module: both titles are already listed, so a 28 re-run keeps these pages in front {"checked": true, "deck_order": ["Circadian clock types across three connectomes", "BANC's 213-neuron clock annotation plated on the 21 types", "Validated clock populations plated on the 21 types", "Nine population snapshots: three bases, three volumes, one scale", "BANC clock: its own annotation vs the FAFB mapping", "male-CNS clock: the conventional nuclei vs the FAFB mapping", "BANC clock annotation tiers: two partitions of its 213, one panel per row", "male-CNS clock annotation tiers: typed, map-claimed, map-reached over 219"], "missing": [], "action": "28 already lists both pages, so a 28 re-run keeps them"},

## Limits
- New pixels were drawn on DROCAT's live tree: §5 grades them working, not quotable, until DROCAT commits and this run repeats. Reused panels inherit the grade of the render they came from (`sets5` was itself dirty).
- The one diagram is not a scale claim: its bar is `neurons / population`, printed in the caption's percentage.
- A `t0` panel beside a `t1` panel is not two halves of a page: `t0` rows overlap each other and feed the partitions, and only the grouped rows sum to 213. The caption carries the group name for exactly that reason.

## Next
- Look at `figures/<producer>-clock_profile_plate/<page>.png` for each new page, and re-render through LibreOffice before quoting anything on it.
- If the article wants these as a figure, the honest caption is the census table above: 1 of 16 rows has no neurons to draw, and every other row is a group drawn as arbor overlays — that ratio is why this page replaced the breakdown one, where 39 of 73 rows had no disjoint set behind them.

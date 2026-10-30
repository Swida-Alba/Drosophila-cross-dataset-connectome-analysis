# 149 — FMshared: FAFB+MCNS shared figures with BANC support  (2026-10-30)

**Question.** The 32-type FMshared figure set re-based on the FAFB∧MCNS shared set instead of the all-three set: which connections do FAFB and male-CNS both carry, and which of them does BANC also carry?

**Assignment.** The canonical 32-type bodyId assignment of 2026-10-29 (FAFB 242, MCNS 245, BANC 197; s-CPDN3c2 replaces cd2; 21/14/34 neurons reassigned in FAFB/MCNS/BANC).

**Basis.** FAFB∧MCNS shared = both volumes carry the directed type edge at ≥3 (type-edge / I-O); a pair is mirror-paired in both volumes (hemisphere); or both volumes relay the pair with no direct synapse (relay). BANC support = BANC carries the type edge / its mirror pair / the relay pair / the I/O edge.

**Counts.** Type edges **264** (BANC supported **155**, FAFB+MCNS only **109**); hemisphere **140 ipsi / 43 contra** (52 / 23 BANC); relay **97 pairs** (35 / 62) and, on the two hop views, **53 resolved / 87 all-paths FM-shared hop edges** (both FAFB and MCNS carry the hop; 18 / 33 relay classes); direct I/O **2,267 edges** (823 supported); transmitter consensus glutamate 177 / acetylcholine 43 / no agreement 44, **128 outlined**.

**Encoding.** The relay hop pages keep only hops carried by **both FAFB and MCNS** — a one-volume hop is a route of an FM pair, not an FM-shared edge — so the resolved page is **44 nodes / 53 edges** (18 classes) and the all-paths page **59 nodes / 87 edges** (33 classes); dropped single-volume hops fall from 232 / 219. Each hop edge's hover carries its FAFB and MCNS hop synapses, the BANC support class, and each routed pair's F/M/B route synapses. Heatmaps: Greens = BANC supported, Oranges = FAFB+MCNS only; shade = FAFB+MCNS mean synapses. **Every edge weight and every matrix cell is the FAFB+MCNS mean** — BANC support only sets the colour/outline class and never enters a value (verified: 264 type-matrix cells, 183 hemisphere cells, 1,100 I/O cells and 4,096 coverage-average cells all equal the FAFB+MCNS mean). Every network edge's hover carries the per-dataset values — FAFB / MCNS / BANC (`absent` where absent); the relay hop pages carry FAFB/MCNS hop synapses plus the pair's BANC support. Networks: edge colour = support, opacity = strength band; the relay pair keeps dashed = indirect. The transmitter page fills with the FAFB+MCNS consensus and outlines BANC-supported edges except the grey no-agreement cells. The two I/O shared top-10 networks are the current pages, copied unchanged.

**Node colours.** Clock nodes use eleven class hue slots evenly spaced around the wheel (360/11°), single-type slots interleaved so DN1p, s-CPDN3 and APDN3 clear >40°; members of a class are 3° apart. Saturation is half the palette mean (0.336) and lightness 1.20× its mean (0.625); relay nodes stay light grey.

**Edge opacity.** Strength bands 1–20 / 21–50 / 51–100 / >100 synapses render at 10 / 40 / 70 / 100 % line opacity.

**Node hover.** Every one-interlayer relay node carries its per-dataset names in the hover box (`Names by dataset`: FAFB / MCNS / BANC; a dataset with no resolved equivalent is omitted); class nodes also report how many volumes route through them.

**Node labels.** A resolved relay class reads `MCNS(FAFB)` when the two names differ and plain `MCNS` when they agree; BANC's spelling and any multi-name sets stay in the hover.

**Page settings.** All seven FM matrix heatmaps open on the √ scale, Show Values on, 0 in the ignore list and Square Cells locked. Values are toggled from the load handler because enabling them before the first render blanks the canvas.

**Renderer.** Re-rendered on DROCAT `58401e24` (clean): translucent arrowheads now composite on the canvas and in exported SVG — an arrow over its own shaft and over other arrows blends instead of erasing them; hollow arrows keep their cut-out. Page data, colours, counts and values are unchanged; only the arrowhead compositing differs.

**Outputs.** `data/clock-network-32types/FMshared/`: 16 matrix/network pages, the 12 coverage pages (`150`), README, manifest and the derived tables.

**Caveats.** Relay hop pages are FM-shared by edge as well as by pair: single-volume hops are omitted, and a hop shared by pairs with different BANC support stays grey (`mixed`). I/O heatmaps show the top 100 partners by shared weight (429 input / 477 output); the full sets are in the table. They now draw every FM edge of those rows: the standalone heatmap builder's default top-1,000-edge trim had silently zeroed 139 input cells, so the limit is set to the edge count. The copied I/O shared networks keep their solid/dashed BANC grammar. Relay pair ratio columns are not re-derived; the metric is the relayed synapse count. The resolved and all-paths pages colour by BANC support, not NT. Hop shares into a non-clock relay are stored as 0. The FM maximum weight is 803.5, so one cell saturates the shared 0–800 domain.

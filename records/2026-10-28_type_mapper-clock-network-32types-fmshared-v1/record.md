# 149 — FMshared: FAFB+MCNS shared figures with BANC support  (2026-10-28)

**Question.** The 32-type FMshared figure set re-based on the FAFB∧MCNS shared set instead of the all-three set: which connections do FAFB and male-CNS both carry, and which of them does BANC also carry?

**Basis.** FAFB∧MCNS shared = both volumes carry the directed type edge at ≥3 (type-edge / I-O); a pair is mirror-paired in both volumes (hemisphere); or both volumes relay the pair with no direct synapse (relay). BANC support = BANC carries the type edge / its mirror pair / the relay pair / the I/O edge.

**Counts.** Type edges **265** (BANC supported **139**, FAFB+MCNS only **126**); hemisphere **141 ipsi / 44 contra** (47 / 23 BANC); relay **98 pairs** (37 / 61); direct I/O **2,251 edges** (791 supported); transmitter consensus glutamate 173 / acetylcholine 45 / no agreement 47, **139 outlined**.

**Encoding.** Heatmaps: Greens = BANC supported, Oranges = FAFB+MCNS only; shade = FAFB+MCNS mean synapses. Networks: edge colour = support, opacity = strength band; the relay pair keeps dashed = indirect. The transmitter page fills with the FAFB+MCNS consensus and outlines BANC-supported edges. The two I/O shared top-10 networks are the current pages, copied unchanged.

**Page settings.** All seven heatmaps open on the √ scale, Show Values on, 0 in the ignore list and Square Cells locked. Values are toggled from the load handler because enabling them before the first render blanks the canvas.

**Outputs.** `data/clock-network-32types/FMshared/`: 16 pages, README, manifest and the derived tables `11_fm_shared_classes.csv`, `12_fm_hemisphere_{ipsi,contra}.csv`, `16_fm_relay_pairs.csv`, `20_fm_direct_io_shared.csv`.

**Caveats.** I/O heatmaps show the top 100 partners by shared weight (428 input / 478 output); the full sets are in the table. The copied I/O shared networks keep their solid/dashed BANC grammar. Relay pair ratio columns are not re-derived; the metric is the relayed synapse count. The resolved and all-paths pages colour by BANC support, not NT. Hop shares into a non-clock relay are stored as 0.

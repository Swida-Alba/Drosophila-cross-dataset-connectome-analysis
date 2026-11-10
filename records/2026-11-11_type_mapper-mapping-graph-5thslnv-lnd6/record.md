# 2026-11-11 — the `5thsLNv_LNd6` mapping levels as one mapping-graph-styled flow network (`type_mapper-mapping-graph-5thslnv-lnd6`)

**Asked for:** a "mapping level file" of the MCNS type **5thsLNv_LNd6**, drawn as
**FAFB type → MCNS type → MCNS bodyId flow**, following the styling of the mapping graph HTML —
based on `data/clock_validated_expanded/MCNS_validated_5thsLNv_LNd6_SMP227_network-20261010_180000.html`.

**Script:** `analysis/248_mapping_graph_5thslnv_lnd6_levels.py`, stamp `20261111_001229`.
**Backend:** DROCAT `c8374433`, **`drocat_dirty: true`** — working figure until DROCAT commits;
a fresh-stamp re-run is then the quotable copy.

## What was composed, element for element

The validated network draws this case in EVIDENCE direction — bodyId → claimed FAFB type, with
three HEADER legend nodes — and holds no type-level edges; the mapping graph holds the type-level
edges (in mapping direction already) but no bodyIds. `248` composes the two, nothing re-derived:

* **Node data** (7) verbatim from the validated network (`68924dbbb06f…`): the `5thsLNv_LNd6`
  type node, its four validated bodyIds, and the settled FAFB pair `5th-LNv` + `LNd_CRY+_ITP+`.
  Gate: exactly one centre node, exactly 4 membership edges, each bodyId claiming exactly one
  FAFB type, and the pair is exactly {5th-LNv, LNd_CRY+_ITP+}.
* **Membership edges** (4) verbatim from the same file (`5thsLNv_LNd6 → bodyId`, weight 1, each
  with its `assigned side: R` custom label — all four members are R-side, the validated split),
  re-keyed `edge_2`–`edge_5`.
* **Type-level edges** (2) from the mapping graph's newest generation (`61661032e0ad…`): its
  FAFB-type → `5thsLNv_LNd6` edges (weight 2 — the two neurons each route carries; tooltip
  `maps via: 5th-LNv[FAFB·type] → s-LNv_a → … → 5thsLNv_LNd6[FAFB·type]`, and the LNd route via
  `LNd_a`), composite ids substituted down to this figure's short names, re-keyed
  `edge_0`/`edge_1`. Gate: exactly one such edge per FAFB type.
* **Page styling** from the mapping graph's state (`43`'s FAMILIES state file): slate
  `rgb(100,116,139)` @ 0.6 edges, font 8 / node 30 / edge width 3 / arrow 4 / log_e scale /
  round-square, group defaults — copied wholesale, with the per-element lists AUTHORED for this
  figure: positions along the flow (FAFB types x −330, the MCNS type at 0, bodyIds x 330, each
  bodyId on its type's band), fills at the mapping graph's dataset hues @ 0.6 (FAFB orange,
  MCNS blue). Node widths are sized to their labels like the mapping export does (45/50/62/72 px
  here, measured in the page's own font through `41.measure_label_px`) — the first render at a
  flat 50 × 20 overflowed `5thsLNv_LNd6` and `LNd_CRY+_ITP+` out of their boxes and was discarded
  in-session (stamp `20261111_001047`, never committed). `zoom`/`pan` stripped; the baked fit
  opens at zoom 1.66. The validated network's HEADER legend nodes are deliberately not carried —
  the layout itself states the levels, which is the mapping-graph styling asked for; the SMP227 /
  s-CPDN3B / s-CPDN3D half of the source network is not part of the request and stays out.

## The figure

`figures/type_mapper-mapping_graph_5thsLNv_LNd6-20261111_001229.html` — sha256 `6824d7679a2c…`,
2,530,049 B. Ribbon reads **7 nodes, 6 connections**, groups FAFB (2) / MCNS (5). Gates: the
re-render drew the same 7/6 graph before the composed arrays were written verbatim and re-parsed
to prove it; 0 external references; headless Chrome over the filed copy — 7 nodes at the authored
positions within 0.5 px, rendered box 62..1258 × 170..652 of 1320×822, fills exactly the two
dataset hues @ 0.6, all six edges at the slate base, 166,733 B painted. Screenshot inspected at
1500 × 1400 (164,878 B): both orange FAFB types on the left pointing into the blue MCNS type,
which fans out to its four blue bodyIds, top band the `5th-LNv` pair (13531, 12254), bottom band
the `LNd_CRY+_ITP+` pair (11901, 14633).

## Next steps

* The user inspects the figure.
* Once DROCAT commits the vispath work, re-run with a fresh stamp for the quotable copy.

---

# Same hour: the BANC layer added (`--with-banc`)

The user asked for "a new version of the 5thsLNv_LNd6 file with BANC nodes added". The BANC
claims live in the mapping graph on the FAFB types, not on the MCNS type: `edge_1` (FAFB
`5th-LNv` → BANC `s-LNv_a`, w2) and `edge_31` (FAFB `LNd_CRY+_ITP+` → BANC `LNd_a`, w2) — BANC
type-level nodes (w2 = the two claimed neurons each). `248 --with-banc` pulls them the way it
pulls the type-level edges: node data verbatim from the mapping graph (composite ids substituted
to the figure's short names), edge data verbatim re-keyed `edge_6`/`edge_7`, the BANC group
declared (`#2ca02c`) with the mapping graph's green `rgb(44,160,44)` @ 0.6, each BANC node placed
directly below its FAFB type (types at y −170/+90, BANC at −90/+170, the MCNS type at their mean
−40, bodyIds unchanged on the right).

Output `figures/type_mapper-mapping_graph_5thsLNv_LNd6-20261111_020049.html` — sha256
`f65edeac4b97…`, 2,533,090 B; ribbon reads **9 nodes, 8 connections**, groups FAFB (2) / MCNS
(5) / BANC (2). The family now keeps ONE live generation: the no-BANC version
(`…-20261111_001229.html`, sha `6824d7679a2c…` taken before the move) is archived at
`archive/2026-11-11_superseded/020051/figures/`. Gates reproduced: the re-render drew the same
9/8 graph before the composed arrays were written verbatim and re-parsed; 0 external references;
headless Chrome — 9 nodes at the authored positions within 0.5 px, three dataset fills @ 0.6,
slate edges, zoom 1.66, box 62..1258 × 112..710 of 1320×822, 175 kB painted; screenshot
inspected at 1500 × 1400 (175,837 B). Same working-figure grade (DROCAT `c8374433` dirty). The
no-BANC run's manifest is preserved under its stamp.

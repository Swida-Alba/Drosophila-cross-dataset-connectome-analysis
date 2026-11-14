# 2026-11-02 — preliminary photo → clock → DN network composed from stored legs

## Question

While the direct type-level photo→descending production is still running, can
the two stored shared legs be composed into a usable photo→clock→DN network
with the same cross-dataset hover and BANC support as the other
`clock-paths-32types` pages?

## Script

`analysis/178_photo_to_descending_preliminary_composed.py`

## Inputs

- `data/clock-paths-32types/photo-to-clock/3pct/tables/115_shared_paths.csv`
  — FAFB+MCNS shared photo→clock paths, **1,854** (3 %).
- `data/clock-paths-32types/modules/1pct_sparse/tables/output/<family>/full_paths.csv`
  — FAFB+MCNS shared clock→DN exact-type paths, **56,621**, seven families
  (1 % sparse output-desc lane).
- `data/processed/clock_network_32types_paths/photo3pct/production/<dataset>/route_connection_type.csv`
- `data/processed/clock_network_32types_paths/clock_net_module_type_paths_1pct_sparse_output_desc_v1/production/output_desc/<dataset>/route_connection_type.csv`
  — stored BANC direct type edges at the legs' ≥3-synapse floor, and the
  FAFB/MCNS NT calls.

Both leg productions are the 32-type clock-paths lane
(`records/2026-10-31_type_mapper-clock-paths-32types/`); their own
`route_provenance.json` files remain the authority for the leg runs.

## Method

1. Keep shared photo paths whose target is one of the 32 clock labels and
   shared clock paths whose source is a clock label.
2. Intersect the photo targets with the clock sources: **13 junction clocks**
   (`5th-LNv`, `APDN3a–d`, `DN1a`, `DN1pA–E`, `DN2`, `LNd_CRY+`). Only 719 of
   the 1,854 shared photo paths reach one.
3. Compose a photo backbone with a clock backbone at a junction. A pair is
   kept only when no type is revisited across the junction
   (`revisit_policy=simple`, matching the direct lane): the type set before
   the junction and the type set after it must be disjoint. **322,736** of
   2,980,182 raw type pairs were dropped across all families; the kept total
   is **2,657,446** type-level composed paths.
4. Collapse non-clock relays. Every clock hop and every exact DN type is
   preserved; the edge hover records the actual hop range and the most
   frequent relay samples.
5. BANC support is the direct type edge between the two displayed nodes in
   that leg's stored BANC connection table (≥3-synapse floor; photo leg 3 %,
   clock leg 1 %; no new BANC path run). Edges are solid when present, dashed
   when absent, and the hover reports BANC weight / ratio / adj / edge count /
   NT. A pair pruned below the leg's adjusted-ratio threshold is not counted.
6. Edge NT: FAFB/MCNS consensus on a direct edge; for a collapsed edge, the
   NT of the final hop into the target (labelled "last hop" in the hover),
   with the BANC direct NT as fallback. Grey = no call.
7. Render with an explicit three-band layout (photo | clock shortest-hop
   columns | DN block), injected after the page's own layout so the open view
   is framed.

## Results

| view | photo paths | clock paths | composed | dropped | edges | nodes | BANC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| overview | 719 | 56,621 | 2,657,446 | 322,736 | 486 | 41 | 55 |
| DNc | 176 | 17 | 1,332 | 32 | 37 | 14 | 8 |
| DNd | 719 | 2,348 | 107,964 | 8,420 | 274 | 37 | 39 |
| DNg | 638 | 12,336 | 575,827 | 81,650 | 1,135 | 113 | 47 |
| DNge | 577 | 6,130 | 336,913 | 35,614 | 879 | 108 | 42 |
| DNp | 701 | 14,043 | 627,392 | 95,362 | 1,270 | 102 | 54 |
| DNpe | 662 | 12,732 | 598,947 | 69,149 | 1,024 | 79 | 63 |
| DN_other | 701 | 9,015 | 409,071 | 32,509 | 704 | 67 | 41 |

All seven families are reached, with exact DN types on the per-family pages.
The overview keeps 7 family targets; 30 of the 32 clock types occur on
composable paths. The two absent clock types are `l-LNv` and `s-LNv`, which
are not interior clocks of any composable shared path.

The type-simple filter changed weights (e.g. DNp 722,754 → 627,392 composed)
but not the topology: every edge had at least one valid composition. An
earlier version keyed the valid-pair dictionaries by the wrong side and
silently zeroed most clock paths; it was caught by checking a known edge
(`5th-LNv→s-CPDN3a1`) that had disappeared, and fixed before delivery.

## Decisions

- **Type-level composition, no new pathfinding.** It is the fastest usable
  preliminary view, and the direct type-level run remains the continuous
  check.
- **13 junction clocks only.** The clock→DN shared lane has 13 clock sources;
  the 19 other clocks cannot extend to a DN in this composition. This is
  stated in every page note and in the folder README.
- **Collapse non-clock relays, keep clock hops.** The all-node union is 8,711
  edges / 2,294 nodes (too dense); the clock backbone is 486 / 41 on the
  overview and 37–1,270 edges per family.
- **No BANC path run.** Support is read from the stored BANC connection
  tables at the legs' ≥3 floor, which is the same direct-edge evidence used
  by the other support pages.
- **Explicit three-band layout.** Dagre produced one diagonal fan and the
  page's 0.35× open-fit left family pages off-screen. The injected preset
  puts photo sources, clock layers and DN types in three bands and calls
  `cy.fit`.

## Caveats

- Type-level only: the photo leg and clock leg need not share a clock bodyId,
  so this is not a continuous bodyId path topology.
- The photo leg is 3 % (the only shared photo→clock production) and the clock
  leg is 1 %; the composed effective gate is 1 %.
- BANC solid means a direct edge between the displayed pair, not evidence for
  the collapsed route through non-clock relays.
- The earlier direct FAFB+MCNS 1 % full-path shared set was empty; this page
  is a type-level composition and does not replace that result.

## Full path-level hybrid version (179)

User request: keep the hybrid, but display every intermediate node. The
collapsed backbone is replaced by direct type→type edges rebuilt from the
selected leg paths.

**Selection.** Hybrid top-3 per pair on each leg:
- photo→clock: top-3 per (source, clock target), 3 % shared;
- clock→DN: top-3 per (clock, exact DN type) at **1 % for DNc/DNd** and
  **3 % for the other five**.

Top-3 is deterministic within a pair: `min_ratio_adj` descending, the leg's
minimum weight descending, then the path. Composition is type-simple.

**Counts.** DNc 72/53, DNd 619/345, DNg 190/123, DNge 67/57, DNp 199/121,
DNpe 171/102, DN_other 168/103 edges/nodes; all-family union **795 edges /
457 nodes / 483 BANC-supported**, 54 exact DN types. Pages:
`data/clock-paths-32types/photo-to-descending/preliminary_composed/figures/
photo-to-descending_preliminary_full-paths_{hybrid_all,<family>}.html`;
tables `full_hybrid_{summary,edges_*,nodes_*}.csv`.

**Why 1 % top-3 per exact pair was too dense.** Top-3 is per pair, and the
number of clock→DN pairs grows from 135 at 3 % to 2,733 at 1 % (323 exact DN
types). That selects 7,530 paths at 1 % vs 317 at 3 %, hence 4,226/1,639 vs
307/198 edges/nodes. Grouping top-3 per (clock source, DN family) at 1 %
instead gives 493/321 with 55 DN types; the hybrid keeps exact-type breadth
for DNc/DNd (which have no >3 % shared paths) at 795/457.

**Native-name caveat.** The shared paths are exact at the mapped canonical
level. A volume's native relay spelling can differ (e.g. canonical
`Cm18→MeVP15` is FAFB `Sm43→MTe06`), so a canonical intermediate edge need not
have a single native connection row. The page therefore uses the contributing
leg paths' minima for FAFB/MCNS edge values and the canonical row for NT;
BANC support remains the stored canonical-pair table. Edge width is the mean
leg-min synapse value; the hover gives the composed shared-path count.

**Layout.** fCoSE force layout plus a forced fit; the all-family page is a
dense reference and the seven family pages are the readable drill-down.

## Next steps

**Direct 7-hop type runs stopped 2026-11-02 18:5x.** FAFB and MCNS were
stopped after **6 h 49 m** with no `route_paths_type.csv`; only
`scope_table.csv` exists. The global 50 M cap had not been hit, there was no
per-pair progress, and sampling showed GC-bound per-pair sorting. No
checkpoint exists, so the next attempt restarts from scratch. See
`records/2026-11-01_type_mapper-photo-to-descending/resume_state.md`; the
planned next attempt is option 1 (in-process batch driver with per-pair
logging, a bounded per-pair cap, and GC frozen after graph build).

- When a direct run finishes, gate it and compare its continuous
  clock-including paths against this preliminary composition.
- If the direct run is complete, render the exact-type shared top-3 pages
  (`analysis/173_photo_to_descending_type_top3.py --all-types`).

## Provenance

`provenance.json` in this folder: DROCAT `d46f7857`, branch `v4.5.0`, clean,
`/Users/apple/anaconda3/bin/python`. The composition is deterministic from the
stored leg tables; the leg runs' own provenance files remain the authority for
their pathfinding settings.

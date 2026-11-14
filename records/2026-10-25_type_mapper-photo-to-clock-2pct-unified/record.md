# Photo-to-clock 2 % shared production — pre-change (2026-10-25)

> **Pre-change under the 3 % contract.** The current pathfinding gate is 3 %,
> with a 5 % summary, direct-only networks, new page names and `MCNS` +
> `(FAFB)` node labels. This 2 % production is retained as historical evidence.

**Question.** Rebuild the 2 % photo→clock shared production under the unified
criteria: FAFB+MCNS shared at exact 2 % adjusted ratio, BANC direct edge-finding
support at ≥3 synapses, top-1000 per pair, per-path min-adj storage, and the
NT/strength/line-style visual grammar.

**Scope.** The shared production only: three pages (direct support, path
diagnostic, path-edge diagnostic) and their tables. Per-dataset and conserved
pages remain the pre-change generation in this rerun.

**Scripts.** `analysis/112_photo_2pct_direct.py` (2 % pathfinding source,
already certified) and
`analysis/113_photo_2pct_three_banc_support_networks.py --direct-finding`
(shared mapping, BANC direct support, storage, pages).

**Versions.** DROCAT `495a6ac5` clean (`drocat_dirty=false`); datasets
`flywire_FAFB_v783`, `male-cns:v1.0`, `banc_v888`; BANC connectivity cache
`cache/banc_v888/connections.parquet` (source signature
`1788534449183027449:105389775`).

## Pathfinding source (`112`)

Exact realized `min_ratio_adj > 0.02`; ≥3 synapses; top-1000 per
`(source,target)` pair; simple revisits; clock relays; walk cap 50,000,000.
FAFB/MCNS common max-of-local `Lt` (`max_hops` 3–7); BANC local `Lt`
(`max_hops` 2–9; `T1` no path).

| Volume | Raw paths | Mapped paths | Sources | Clock types | Top-k certified | Hit 1,000 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| FAFB | 5,491 | 5,124 | 4 | 21/21 | 84/84 | 0 |
| MCNS | 6,336 | 6,119 | 4 | 21/21 | 84/84 | 0 |
| BANC | 8,769 | 8,508 | 12 | 21/21 | 273/273 | 0 |

**Cutoffs.** `113_pair_budget.csv` has **441** volume/pair rows: no pair reaches
top-1000 or a budget stop at 2 %, so `applied_adj_threshold` and
`shared_applied_adj_threshold` are blank; `weakest_accepted_adj` is retained
where available. No pair is budget-blocked.

## Shared topology

FAFB+MCNS exact mapped paths: **1,476 paths / 611 edges / 215 nodes /
21 clock types**. Five edges leave a visual source; 29 are intra-clock; 733
paths contain more than one clock token.

## BANC support (direct finding)

The production uses DROCAT's **direct connection fetch**
(`_fetch_path_connections`, the query behind `FindDirectConnections`) with the
explicit BANC source/target bodyIds and `min_synapse_num=3`. The public wrapper
additionally builds full bodyId matrices and generic plots; those are not part
of the support set and were skipped. The direct run returned **37,062 bodyId
edges**, grouped to **247 canonical / 261 visual-source type pairs**.

| Support view | Supported edges | Share of 611 | Paths |
| --- | ---: | ---: | ---: |
| Direct edge (support) | **266** | 43.5 % | — |
| BANC path-edge list (diagnostic) | 136 | 22.3 % | — |
| BANC path (diagnostic) | 56 | 9.2 % | 64 / 1,476 |

Of the 266 direct-supported edges, **241** match a canonical type edge and
**25** a visual-source label. The conservative mapper cannot represent **75
of 215** shared nodes in BANC; **296 of 611** edges touch one, so the headline
is a lower bound. Of the **315** representable edges, **266 (84.4 %)** are
directly supported and 49 are not. Visual source→first-BANC-layer edges are
never supported.

The 64 complete BANC paths split `R1-6` 36, `HBeyelet` 26, `R8` 2, `R7` 0;
path support is a visual downstream-suffix diagnostic, not the support rule.

## Storage

`113_shared_paths.csv` now carries, per path: per-volume `min_ratio_adj` and
`min_weight`, `mean_min_ratio_adj`, `min_ratio_adj` (minimum over holders),
`shared_min_ratio_adj = min(FAFB, MCNS)`, `conserved_min_ratio_adj`,
`pair_rank`, `pair_accepted`, support volumes and the path/diagnostic flags.
`113_pair_budget.csv` is the per-pair cutoff table. `113_shared_edges.csv`
carries the FAFB/MCNS means, NT consensus and BANC direct support; `113_shared_nodes.csv`
has 215 nodes. `113_banc_direct_shared_edges.csv` is the direct-finding table.

The stored 2 % paths support later views without pathfinding:

| Threshold | Paths | Edges | Nodes | Clock types |
| --- | ---: | ---: | ---: | ---: |
| 2 % baseline | 1,476 | 611 | 215 | 21 |
| 5 % | 103 | 110 | 72 | 18 |
| 10 % | 6 | 10 | 10 | 4 |

## Threshold views (3 % / 5 %)

Direct-edge-supported networks built from the stored 2 % shared paths; no
pathfinding:

| View | Paths | Edges | Nodes | Clock types | Direct-supported edges |
| --- | ---: | ---: | ---: | ---: | ---: |
| 3 % | 537 | 314 | 133 | 21 | **148 (47.1 %)** |
| 5 % | 103 | 110 | 72 | 18 | **55 (50.0 %)** |

Pages: `data/clock-paths/photo-to-clock/2pct-direct/figures/thresholds/{3pct,5pct}/photo_to_clock_2pct_shared_banc_direct_edge_support_{3pct,5pct}_network.html`.
Tables: `tables/thresholds/{3pct,5pct}/114_*`.

## Rendering

Edge hue = NT consensus (article palette, grey no consensus); edge alpha =
mean adjusted-ratio strength band (1–5 % 0.3, 5–10 % 0.6, >10 % 1.0); line
style = support only — **dashed = shared without BANC support**, **solid =
BANC-supported**. The legend has NT, strength and line-style sections; support
group swatches are neutral. The three pages were rendered and visually checked.

## Gates

- Every mapped path clears `min_ratio_adj > 0.02`; every shared path is exact
  in FAFB and MCNS; every target is one of the 21 clock labels.
- All 84/84/273 pairs top-k certified; none hit 1,000; no budget-blocked pair.
- The direct table has 247 canonical + 261 visual-source pairs; 266 shared
  edges supported; no visual first-layer edge supported.
- Per-path `min_ratio_adj` is the minimum over holders, not the mean;
  `mean_min_ratio_adj` is separate; `shared_min_ratio_adj` uses FAFB/MCNS only.
- Threshold views reproduce from the stored table alone (5 %: 103/110/72;
  10 %: 6/10/10).
- Page payload has NT hue, `edge_alpha`, solid/dashed line style and the
  line-style legend.

## Backend deviation (disclosed)

The contract names `FindDirectConnections`; this production uses its
underlying direct connection fetch because the public wrapper's bodyId matrix
and generic visualization step is not part of the support result and made the
full 13k-source run impractically slow. The direct bodyId edge set is the same
query at `min_synapse_num=3`; the 266-edge support set matches the earlier
cache-derived validation exactly. The wrapper remains available for an
independent audit.

## Outputs

- `data/clock-paths/photo-to-clock/2pct-direct/tables/113_*`
- `data/clock-paths/photo-to-clock/2pct-direct/figures/photo_to_clock_2pct_shared_banc_{direct_edge,path,path_edge}_support_network.html`
- lane README: `data/clock-paths/photo-to-clock/2pct-direct/README.md`
- superseded prototype: `archive/2026-10-25_superseded-photo-2pct-prototype/`

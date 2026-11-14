# Photo-to-clock 3 % preliminary production (2026-10-25)

**Question.** Run the photo→clock lane at the new 3 % adjusted-ratio baseline,
store each dataset's accepted source data, and test the 3 % main / 5 % summary
direct-only networks with per-dataset edge data and MCNS+(FAFB) node labels.

**Scripts.** `analysis/112_photo_2pct_direct.py --threshold 0.03` (pathfinding;
the script is now threshold-parameterized) and
`analysis/115_photo_3pct_production.py` (mapping, source stores, direct BANC
support, 3 % main and 5 % summary pages).

**Versions.** DROCAT `495a6ac5` clean (`drocat_dirty=false`); datasets
`flywire_FAFB_v783`, `male-cns:v1.0`, `banc_v888`; BANC direct connection
fetch at `min_synapse_num=3`.

## Pathfinding

Exact realized `min_ratio_adj > 0.03`; ≥3 synapses; top-1000 per pair;
simple revisits; clock relays. FAFB/MCNS use the common max-of-local `Lt`;
BANC uses local `Lt` (86 no-path pairs).

| Volume | Raw | Mapped | Sources | Clock types | Top-k certified | Hit 1,000 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| FAFB | 5,061 | 4,713 | 4 | 21/21 | 84/84 | 0 |
| MCNS | 3,872 | 3,741 | 4 | 21/21 | 84/84 | 0 |
| BANC | 2,514 | 2,335 | 11 | 21/21 | 273/273 | 0 |

`115_pair_budget.csv`: **441** rows, **0 applied cutoffs**, **0
budget-blocked** pairs.

## Source data stores

`data/clock-paths/photo-to-clock/3pct/source_data/`:

| Dataset | Paths | Edges | Nodes |
| --- | ---: | ---: | ---: |
| FAFB | 4,713 | 1,004 | 342 |
| MCNS | 3,741 | 940 | 342 |
| BANC | 2,335 | 754 | 380 |

Each dataset has `<ds>_paths.csv` (mapped + native path, source/target, min
ratio/weight, intra-clock edges), `<ds>_edges.csv` (per-hop mean
weight/ratio/adj, path count, NT) and `<ds>_nodes.csv` (canonical node,
`name_FAFB`, `name_MCNS`, `name_BANC`, role, degree). BANC source paths use
its native visual sources; the shared topology uses the parent-prefixed
BANC paths.

## Shared 3 % production

FAFB+MCNS exact mapped paths: **1,166 paths / 454 edges / 184 nodes /
21 clock types**.

BANC support is direct edge finding at ≥3 synapses: **35,015 bodyId edges →
173 canonical / 188 visual-source type pairs → 190/454 supported edges
(41.9 %)**. Only the direct-support network is rendered; solid =
BANC-supported, dashed = shared without BANC. The path/path-edge support
views are not pages.

Edges carry per-dataset data: FAFB/MCNS weight, ratio, adjusted ratio; BANC
direct weight, edge count, max, ratio, adjusted ratio and NT; the BANC
ratio/adj denominator is the post type's full all-pres incoming mass. The rendered
value stays the FAFB+MCNS mean; NT hue and strength alpha are unchanged.

Nodes carry `name_FAFB`, `name_MCNS`, `name_BANC`. Intermediate canvas labels
are the type-mapper-resolved **MCNS name** plus **(FAFB name)** on a new line
only when they differ; clock/source labels stay verbatim. BANC names are in
the node table/hover but not in the canvas label.

## 5 % summary

Filtering the stored 3 % shared paths by `shared_min_ratio_adj > 0.05`:
**157 paths / 130 edges / 83 nodes / 20 clock types**, **63/130** directly
supported. No new pathfinding.

## Rendering

Main page `photo-to-clock_3pct_shared.html`; summary
`photo-to-clock_5pct_shared.html`. Both use the 2026-10-25 grammar: NT hue,
adjusted-ratio strength alpha, **dashed shared (BANC absent) / solid
BANC-supported**, neutral group swatches and a separate line-style legend.
Both pages were rendered and visually checked.

## Outputs

- `data/clock-paths/photo-to-clock/3pct/source_data/`
- `data/clock-paths/photo-to-clock/3pct/tables/115_*`
- `data/clock-paths/photo-to-clock/3pct/tables/5pct/115_*`
- `data/clock-paths/photo-to-clock/3pct/figures/photo-to-clock_{3pct,5pct}_shared.html`
- lane README: `data/clock-paths/photo-to-clock/3pct/README.md`

## Scope and caveats

- Preliminary photo lane only; R7/R8, R1-6/HBeyelet and the module lanes still
  need their 3 % reruns.
- The 2 % production under `2pct-direct/` and its record are pre-change.
- The public `FindDirectConnections` wrapper was bypassed in favour of its
  direct `_fetch_path_connections` query; the wrapper's matrices/plots are not
  part of the support set.

# 2026-09-28 — type-mapper bridge flow network (`type_mapper-flow_network-20260928_113705`)

**Asked for:** store the exported flow-network view of the type mapper's bridges, with the
files that produced it, under `type_mapper-flow_network-<stamp>.html`.

**Command:** `python analysis/09_bridge_flow_network.py` (dry-run first, then applied, then
re-run to prove idempotence). Sources: the Net-Viz run folder
`<DROCAT_data>/plot-network_type-mapper-bridges_20260928_113705/` (its own stem is
`plot-network_drocat_paths_jw0a4jrf_20260928_113705` — the uploaded edge list's tab-side key,
which is why the files are found by suffix, not by name), plus the two curated inputs
`~/Downloads/type_mapper_bridges-edgelist.csv` and `~/Downloads/type_mapper_bridges-layout-3.json`.

## What the figure is

The mapper's **bridge vocabulary as a graph**: 44 directed edges over 14 nodes. Five nodes
are dataset codes — `MCNS FAFB BANC HEMI MANC` — and nine are the columns/vocabulary the
mapper walks between them: `additional_type(s)`, `fafb_cell_type`, `flywireType`,
`hemibrain_cell_type`, `hemibrainType`, `malecns_cell_type`, `manc_cell_type`, `mancType`,
`Alternative Cell Type(s)`. So it answers "through which columns is a type in one release
reachable from a type in another", not "which clock types map where" — it is not
clock-specific and must not be captioned as if it were.

**Weight caveat, load-bearing:** every edge in the input list has `weight = 1`. The Sankey
view of the same graph therefore has uniform link widths — it is a *schematic of the bridge
lanes*, and no flow quantity may be read off it. (`source_group`/`target_group` do carry the
eight grouping labels used to colour it.)

## Saved

| File | Where | Tracked |
| --- | --- | --- |
| the flow network (447 KB) | `figures/type_mapper-flow_network-20260928_113705.html` | yes |
| Sankey (4.9 MB), connection matrix (190 KB), parsed input xlsx (16 KB), the tab's run guide | `data/raw/type_mapping/bridges/type_mapper-flow_network-20260928_113705/…_sankey.html`, `…_heatmap.html`, `…_xlsx.xlsx`, `…_guide.html` | no (§3: `data/` is ignored; the Sankey is 4.9 MB and regenerable from the two inputs) |
| edge list (44 edges) + vispath layout (14 node positions, colors, groups) | `user_data/type_mapper_bridges_edgelist.csv`, `user_data/type_mapper_bridges_layout.json` | **yes — this is the point of the run** |
| manifest (source paths + SHA-256 of all seven) | `records/…/run_manifest.json`, `provenance.json`, this file | yes |

The two inputs are versioned because **this run is not regenerable from DROCAT**: the edge
list was assembled by hand and the layout was saved out of the viewer (`network-state` v2.0,
`timestamp 2026-09-28T04:47:30Z` = 12:47 local, i.e. *after* the 11:37 export — the arranged
positions, not the auto-layout the export used). A figure whose inputs are not versioned has
no reproduction path, so AGENTS.md §3's force-add exception applies.

## Verified

- `09` refuses to file the pair unless the layout's node set equals the edge list's: measured
  **14 = 14, zero diff either way**, and every node name appears in the exported HTML (15×
  `flywireType` in the network view, 30× in the matrix, 9× in the Sankey).
- All seven copies re-hashed SHA-256 against their source; sizes and mtimes preserved
  (`copy2`). Re-running `09` is a no-op that re-hashes rather than rewrites.
- A `--dry-run` preview that printed collapsed sibling names (all three views share `.html`)
  was fixed before it could mislead: destinations now carry the view kind.

## Provenance caveat

`provenance.json` records `drocat_dirty: true` at `7d78fe4` (a sibling session had
`vispath-subproject/src/vispath_pkg/vispath.py` open). §5's rule is ungraded, so this figure
is a working figure, not a quotable one. It is worth noting *why* the flag matters less here
than for a pipeline number — the rendering code is DROCAT's Net-Viz tab, but the content is
the hand-made edge list — while the rendering path being uncommitted is exactly what §5
refuses to publish, so the flag stands.

## Indexed alongside: the viewer's layout backup

`figures/type_mapper-flow_network-20260928_113705-layout-bak.json` (20:15, added by the user
beside the filed HTML) is **not** a viewport-only copy: against
`user_data/type_mapper_bridges_layout.json` it has the **same 14 node keys** but shifted
positions on all 14 (e.g. `HEMI` x 224.1 → 233.4, `hemibrain_cell_type` y 361.5 → 344.6 —
sub-20 px drift), plus `zoom` 0.7531 → 1.1906, a new `pan`, and differing
`nodeGeometry`/`globalStyles`. So it is a later, slightly re-settled state of the same graph,
not a competing layout: the 12:47 file remains the one `09`'s gate verified, and the edge list
owns the node set. Both are kept — the difference is in the drawing, never in the membership.

## Next steps

The originals remain in place (`~/Downloads/…`, and the run folder under `<DROCAT_data>/`);
`09` copied rather than moved. Nothing else in the article cites this figure yet — if it
becomes a methods figure, it needs a caption stating the uniform-weight caveat.

**Also found, not filed:** `~/Downloads/clock_neurons_mapping_network.html` (525 KB, 11:36)
and `~/Downloads/clock_neurons_mapping_network-layout.json` (13:33) — a second,
clock-specific network view with its own saved layout. Different bytes from the bridge
graph, so a separate ingest if wanted (`09 --stamp … --run-dir … --edgelist …`).

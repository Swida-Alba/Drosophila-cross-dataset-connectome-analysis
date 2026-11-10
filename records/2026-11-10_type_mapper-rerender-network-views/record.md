# 2026-11-10 — the flow network re-drawn on the current vispath backend, opened on the user's own arrangement (`type_mapper-rerender-network-views`)

**Asked for:** regenerate `figures/type_mapper-flow_network-pptsafe-20261007_173315.html` (gen 5,
the family's live view) with the updated vispath network backend, applying the layout file
`/Users/apple/Downloads/type_mapper-flow_network-pptsafe-20261007_173315-layout-bak.json` — the
user's own viewer export. Only this family; the other three views are not touched.

**Script:** `analysis/43_rerender_network_views.py --only flow_network --stamp 20261110_220024`
(dry-run, then applied).
**Backend:** DROCAT `c8374433`, **`drocat_dirty: true`** (`vispath.py` and the vispath test
harnesses are uncommitted work in DROCAT's tree), so per §5 this generation is a **working
figure** until DROCAT commits and the run is repeated. Sixteen vispath commits separate this
backend from gen 5's `f1ebc7e`; the render-relevant ones: `b1174c7c` (arrowheads aligned with
anchored edges), `f5afdd4e` (the data-driven edge alpha survives a layout restore),
`84b5d0b2`/`0c382a09` (dash/dot intervals scale with edge width; dashed edges export as
materialized fill geometry), `5727693e` (undirected view + per-edge styling),
`7d190a97` (portable network saves), `057a4dd2`/`8c45c86f`/`14b0800e`/`c8374433` (per-node font
controls and native grouped PPTX export).

## The layout file is a different arrangement, deliberately

The bak beside gen 5 (`figures/type_mapper-flow_network-pptsafe-20261007_173315-layout-bak.json`,
exported 2026-10-09) is that generation's *default* view: rotation 180, gap 140/80, node heights
40, `edgeAnchor: center` + `edgeRoute: flow` serialized, zoom 1.7557 (the baked fit, unchanged by
hands). The Downloads file (exported 2026-10-08 from the page still carrying the 09-28 render's
`graphName`, same 14 node ids) is what the user arranged by hand and asked this run to bake:
**rotation 90, gap 150 × 60, node heights 30** — five round-squares at 80 × 30, nine ellipses at
120 × 30 — with zoom 2.2347/pan, which `43` strips per its standing rule (framing comes from the
baked fit, `state_zoom_pan_inherited: false`). The `reciprocal: merged` display mode is carried,
so the ribbon still reads **14 nodes, 22 connections** while the payload holds all 44 directional
edges.

`43`'s FAMILIES entry for the family was re-pointed from the 09-28 viewer bak (which stays in
`figures/`, cited by `09`'s record) to the new sidecar
`figures/type_mapper-flow_network-pptsafe-20261110_220024-layout-bak.json` — a byte-identical
copy of the Downloads file (sha256 `81ddd620bd98…` both sides) — so a future rerun inherits THIS
arrangement, and the sidecar travels with its generation on the next archive.

## The new generation

| Artifact | sha256 | bytes |
| --- | --- | --- |
| `figures/type_mapper-flow_network-pptsafe-20261110_220024.html` | `72b44bd405eb…` | 2,555,296 |
| source gen 5, archived with its sidecar at `archive/2026-11-10_superseded/220250/figures/` (sha taken before the move) | `1e63708d6cc2…` | 2,006,659 |

The file grows ~0.55 MB of viewer code (Import & Export tab, Edge Route/Edge Anchor cards,
per-node font controls, PPTX export) — the graph payload is gen 5's verbatim: 14 nodes / 44
edges, element order equal to the source in both arrays, written and re-parsed to prove it.
Key deltas recorded, not hidden: the new render adds node `shape`, and edge keys `direction`,
`edge_alpha`, `ratio_adj`, `refilled` that the 09-28-era payload lacks. Gates reproduced: state
position ids set-equal the source's nodes (14/14), 0 external references, headless Chrome over
the filed copy — 14 nodes at the inherited positions within 0.5 px, zoom 1.755, rendered box
63..1257 × 174..648 inside the 1320×822 canvas, shapes ellipse + round-rectangle, sizes
120×30/80×30 (the state's geometry, where gen 5 showed heights 40), fills equal to the state
including its hand-paints (`rgb(44,160,44)` @ 0.2 on `Alternative Cell Type(s)`, the dataset
nodes at their hues @ 0.6 and the type-field nodes @ 0.2), edges uniform `rgb(0,0,0)` @ 0.6,
265 kB painted. Screenshot inspected at a 1500 × 1400 window (261,282 B): the grid reads
rotation 90/gap 150 × 60, everything in frame, nothing hidden.

## Script maintenance this run

1. `--only` families now resolve `newest_view` *before* the live-view requirement, so a narrow
   rerun is not blocked by an unrelated retired family — the `MCNS_validated_SMP227_network`
   family was retired on 2026-10-10 (superseded by the SMP540/SMP217 view) and its ledger entry
   is now `null` in the manifest. A *selected* family with no live view still hard-fails.
2. The manifest's families ledger tolerates that `null` (the first apply crashed exactly there —
   after filing and archiving, before the manifest write). The partial run was reverted byte-exact
   (gen 5's restored sha re-verified `1e63708d6cc2…`, the archive folder removed, the half-filed
   copy and working render deleted) and the operation re-run under the same stamp; the filed
   bytes are the clean second run's.
3. `43`'s FAMILIES roster still carries the retired SMP227 entry and the live CB4091 one; a
   full-roster rerun needs that roster revisited — not this run's scope.

## Next steps

* The user inspects `figures/type_mapper-flow_network-pptsafe-20261110_220024.html`.
* Once DROCAT commits the vispath work, a rerun with a fresh stamp produces the quotable
  generation of the same figure.

---

# Follow-up the same evening: the mapping graph, the family's second run today

The user asked for the same treatment on `figures/type_mapper-mapping_graph-20261007_173315.html`:
regenerated as `figures/type_mapper-mapping_graph-20261110_221336.html` (sha256 `61661032e0ad…`,
2.67 MB) by `43 --only mapping_graph --stamp 20261110_221336`, inheriting its payload from gen 5
verbatim (103 nodes / 85 edges, order recorded: node order differs, panel-export by dataset vs
vispath first-appearance, edges as source) and its arrangement from the family's state source, the
2026-10-03 viewer export — the same state file that styles `41`'s renders. Key deltas as in the
flow-network run (node `shape`; edge `direction`/`edge_alpha`/`ratio_adj`/`refilled`). Gates
reproduced: state ids set-equal 103/103, 0 external references, headless Chrome at ≤0.5 px, zoom
1.74, box 63..1258 × 115..707 of 1320×822, the three dataset fills @ 0.6, **371 kB painted —
gen 5's own painted byte size**, so again nothing visible moved beyond the page chrome. Gen 5 and
its sidecar bak went to `archive/2026-11-10_superseded/221354/figures/` (sha taken first: source
`b0caab9d95f4…`).

The same-day-second-run mechanics `preserve_prior_manifest` warns about applied here: `43` has no
call to it, so this run's `run_manifest.json`/`provenance.json` overwrote the flow-network run's.
The morning pair is preserved beside them under its stamp
(`run_manifest-flow_network-20261110_221336.json`, `provenance-flow_network-20261110_221336.json`),
both runs share the record folder, and both live views now derive from DROCAT `c8374433` **dirty**
— the same working-figure grade as the flow network until DROCAT commits.

`247` (`records/2026-11-10_type_mapper-mapping-graph-example/`) then extracted the s-CPDN3A star
from THIS generation, so the example carries the same current page code.

# 2026-10-07 — four network views re-drawn on the current vispath backend (`type_mapper-rerender-network-views`)

**Asked for:** regenerate these four views as **new copies** with the updated vispath network
backend, inheriting their layout and styles, new timestamps as the version marker, and leave the
old files in place until the user has inspected the new ones.

```
data/clock_validated_expanded/MCNS_validated_SMP227_network.html
data/clock_validated_expanded/MCNS_validated_CB4091_SMP217_network.html
figures/type_mapper-flow_network-20260928_113705-pptsafe.html
figures/type_mapper-mapping_graph-20261003_230026.html
```

**Script:** `analysis/43_rerender_network_views.py` (dry-run, then applied; one stamp for the whole
generation, `20261007_022645`).
**Backend:** the same `vispath_pkg.VisualizePath` path as `41`/`42`, reached by importing
`41`'s `render_network` / `payload_arrays` / `read_style_state` / `load_tier_library` /
`FIT_ON_LOAD` / `browser_measure`. **DROCAT `b4ea351`, `drocat_dirty: true`** (52 files,
`vispath.py` among them) — the new copies are working figures like their sources.

## Why the backend matters now

The template has moved since all four files were drawn. `0539765` fixed waypoint drift and
selection revealing waypoints/anchors, `49d085c` documented the **Edge Anchor** mode and the
open-fit, and `b4ea351` added the **one-time open fit with a readable 0.35 zoom floor** and the rule
*"a saved layout always wins"*. That is the exact defect `41`/`42` had to bake around (a fresh
export used to open at zoom 5 on the model origin, and `42` opened clipped), so the new copies carry
the current page code and the framing behaviour is now the toolkit's own.

## What "inherit" means here — and what deliberately is not inherited

* **The graph payload is transferred verbatim** from each cited file: every node's
  `label / node_type / group / role / assigned_group / hemisphere / base_name / color /
  dataset_info` and every edge's `source / target / weight / original_weight / is_negative /
  nt_type / color / ratio / probability / tooltip / custom_labels / scaled_width / id`
  (+ `pair_id / pair_canonical` where present). **Nothing is re-derived from the tables in this
  script** — that is `41`'s and `42`'s job and their derivation gates stay there; re-running them
  is still how the numbers are re-checked.
* **The layout + view state is inherited** from the file's own baked `__SAVED_LAYOUT__`
  (`41`/`42`), else from the viewer-exported `-layout-bak.json` beside it (the two `figures/` views,
  which embed no state): positions, per-node colours/alpha, per-node geometry, per-edge base
  styles, group defaults/memberships, and `globalStyles`.
* **`zoom`/`pan` are NOT inherited** — they frame the graph for the window the exporter happened to
  be using (measured: the mapping graph's state carries zoom 1.466 with pan (870.7, −189.0), which
  frames nothing in a 1320 × 822 canvas). The framing comes from the baked fit step instead, which
  is what the current backend's own open fit does. Recorded per view as
  `state_zoom_pan_inherited: false`.
* **Node order is not preserved** where the backend differs, and that is measured rather than
  hidden: `order_matches_source` is in the manifest — true for all three Net-Viz views, and
  `nodes: false` for the mapping graph, whose panel-side export orders nodes by dataset while
  vispath orders them by first appearance. Membership is gated exactly; the transferred arrays keep
  the source's own ids, which is what keeps the state's positional `edge_N` styles attached to the
  right edges.

## The four copies

| New file (beside its source, source untouched) | Payload | Browser, measured over the filed bytes |
| --- | --- | --- |
| `data/clock_validated_expanded/MCNS_validated_SMP227_network-20261007_022645.html` (1.97 MB, `f7128cde6ef5…`) | 9 nodes / 12 edges, key deltas none, order as source | 9 nodes at the inherited positions, zoom 2.18, rendered box 120..1200 × 62..760 of 1320×822, fills `MCNS #1f77b4`/`FAFB #ff7f0e` @ 0.6, round-rectangle 45×20, 167 kB painted |
| `…/MCNS_validated_CB4091_SMP217_network-20261007_022645.html` (2.00 MB, `c691ce1ecbbc…`) | 31 / 52, key deltas none, order as source | 31 nodes at the inherited positions, zoom 0.85, box 61..1259 × 158..683, same hues, 198 kB |
| `figures/type_mapper-flow_network-20260928_113705-pptsafe-20261007_022645.html` (1.99 MB, `43a23a082761…`) | 14 / 44, **new render emits a `shape` key the 09-28 payload lacks** (recorded), order as source | zoom 1.76, box 63..1257 × 95..727, the state's hand-paints land (`rgb(44,160,44)` @ 0.2 on five nodes, `#000000` @ 0.6 edges, 9 ellipses 120×40 + 5 round-squares 100×40, gap 140/80, **rotation 180°**), 268 kB |
| `figures/type_mapper-mapping_graph-20261003_230026-20261007_022645.html` (2.11 MB, `0fa52fb60814…`) | 103 / 85, `shape` key delta, node order differs (dataset vs first-appearance) | zoom 1.74, box 63..1258 × 115..707, per-node sizes 45/50/55/75 × 20 and the slate `rgb(100,116,139)` @ 0.6 edges exactly as the exported state, gap spinners reading the inherited 0.5 / 7.7, 379 kB |

All four: **0 external `<script src>`/`<link href=http>` references**, every node at its inherited
position within 0.5 px, nothing hidden, the rendered box inside the canvas, and each inspected as a
screenshot at a 1500 × 1400 window.

## Two readings a viewer of the new copies needs

1. **The flow-network copy opens as the old file looks only AFTER importing its layout-bak.** The
   09-28 file embeds no state, so opened fresh it shows the auto-layout and its payload hues; the
   copy bakes the arrangement a person left in the browser (rotation 180°, merged reciprocal pairs,
   the hand-set node colours). That is the inheritance the user asked for, and it is a visible
   change of default — the ribbon now reads **22 connections** because the state's
   `reciprocal.mode = merged` collapses the 44 directional edges for display; the payload still
   holds all 44.
2. **The mapping graph copy changes producer, deliberately.** The original is the type-mapping
   panel's composed export (`src/comparison/mapping_visualization.py ::
   render_composed_mapping_html`); the copy is the **Net-Viz** template drawing the same graph, as
   instructed. Its page chrome is therefore Net-Viz's (ribbon, Edge Anchor, waypoint rings), and its
   `<title>` is the Net-Viz default, not `Mapping graph`. The graph data and the arranged styles are
   the source's, element for element.

## Gates, and what one of them caught

1. the state's position ids are set-equal to the source's node ids (all four: 9/9, 31/31, 14/14,
   103/103) — an arrangement for another graph is refused, not half-applied;
2. the current backend drew the same graph (node id sets and edge `(source,target,weight)`
   multisets equal, counts equal), then the source's element data is written verbatim and the file
   is **re-parsed and compared element for element**;
3. the new file embeds the state and declares the same `extraNodeGroups` with the same hues;
4. 0 external references;
5. headless Chrome over the filed copy: positions ≤0.5 px, fills and alpha equal to what the state
   says (the state wins where it hand-paints a node), rendered box inside the canvas;
6. the versioned name must not exist yet, and no source file is ever opened for writing — verified
   after the run: all four sources keep their committed sha256 (`git status` shows them unmodified).

The gate earned its keep twice: the first transfer merged each element's fields key by key and the
comparison failed on `edge_0..` — the new render's envelope carries `position`/`classes` where the
source's edges carry neither, so a "merge" silently invents fields. It became
*identity check, then write the source's arrays verbatim*, which is both stricter and simpler. And
the strict id-**order** check fired on the mapping graph for a real but harmless reason (ordering
differs between the panel export and vispath), so order is now recorded per view while membership
stays gated.

## Next steps

* The user inspects the four `…-20261007_022645.html` files; the four originals are untouched and
  are removed (or kept) on the user's word, not this script's.
* Once DROCAT commits, re-running `43` with a fresh stamp gives a quotable generation; re-running
  `41`/`42` is what re-checks the numbers behind the two validated views.
* If the copies are adopted as the live files, `09`'s record and §2.4/§2.26 need their shas
  re-pointed, and `41`/`42`'s baked fit can be revisited now that the backend fits on open itself.

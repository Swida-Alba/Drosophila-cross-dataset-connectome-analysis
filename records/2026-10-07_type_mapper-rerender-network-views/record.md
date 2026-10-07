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

---

# Follow-up the same day: one stamp per name, then a full regeneration

## The naming rule the user set

> regenerate again and replace the native time stamps already in the file name. you need to keep
> only one time stamp as suffix.

The first generation appended this run's stamp to the source's own name, so
`type_mapper-flow_network-20260928_113705-pptsafe-20261007_022645.html` carried **two** timestamps —
the rule now lives in `43` as `versioned_name()`: fold every `YYYYMMDD_HHMMSS` out of the source
stem, then append exactly one. The four names became

```
data/clock_validated_expanded/MCNS_validated_SMP227_network-<stamp>.html
data/clock_validated_expanded/MCNS_validated_CB4091_SMP217_network-<stamp>.html
figures/type_mapper-flow_network-pptsafe-<stamp>.html
figures/type_mapper-mapping_graph-<stamp>.html
```

and the rule is **idempotent** (measured: re-running on a generated copy yields the same base, so a
new stamp replaces the old instead of stacking). The working-render folder name now derives from
that base too, so a rerun's directory reads `plot-network_rerender-type_mapper-mapping_graph_<stamp>`.

## The backend moved again, so everything was redrawn end to end

DROCAT went `b4ea351 → 5a0f8f1 feat(vispath): ninth center-directed anchor + adjustable Center
mode` (150 insertions in `vispath.py` committed, plus a further 122/159-line uncommitted delta in the
working tree — still dirty, so the grade is unchanged). "Regenerate the html totally" was read as
the whole chain, not just the copies:

1. **`41` re-run** (`--skip-move`): re-derived from `MCNS_validated_245.csv`, re-rendered, re-gated.
   View `sha256 751a4345d45d…` (1,974,888 B), browser zoom 2.18, box 120..1200 × 62..760 of
   1320×822, 167 kB painted; the edge list `c797d4e96ebe…` untouched. Previous bytes →
   `archive/2026-10-07_superseded/115628/`.
2. **`42` re-run**: `CB4091_SMP217_validated_edgelist.csv` reported **unchanged** again (the
   derivation is deterministic across all three of today's backends), view
   `sha256 dfb1ef503df8…` (2,005,557 B), zoom 0.85, box 61..1259 × 158..683. Previous bytes →
   `archive/2026-10-07_superseded/115632/`.
3. **`43` re-run**, one generation stamp `20261007_115648`, all four sources being the files as
   re-drawn in steps 1–2 and the two untouched `figures/` originals:

| Current copy | sha256 | Browser, measured over the filed bytes |
| --- | --- | --- |
| `data/clock_validated_expanded/MCNS_validated_SMP227_network-20261007_115648.html` (1.97 MB) | `0d5806c8ffbf…` | 9 nodes at the inherited positions, zoom 2.18, box 120..1200 × 62..760, fills `#1f77b4`/`#ff7f0e` @ 0.6, 167 kB painted |
| `…/MCNS_validated_CB4091_SMP217_network-20261007_115648.html` (2.01 MB) | `ba2337f78671…` | 31 nodes, zoom 0.85, box 61..1259 × 158..683, 198 kB |
| `figures/type_mapper-flow_network-pptsafe-20261007_115648.html` (2.00 MB) | `f43def5095c3…` | 14 nodes, zoom 1.76, box 63..1257 × 95..727, the state's hand-paints and merged reciprocal display, 268 kB |
| `figures/type_mapper-mapping_graph-20261007_115648.html` (2.11 MB) | `df2f80cb7147…` | 103 nodes, zoom 1.74, box 63..1258 × 115..707, per-node sizes 45/50/55/75 × 20 and slate edges as exported, 379 kB |

All four: 0 external references, positions within 0.5 px, fills equal to what the state says, and
the two `figures/` copies inspected as images at a 1500 × 1400 window (their PNGs are byte-size
equal to the previous generation's within 2 bytes — `5a0f8f1`'s anchor work changed the controls,
not this rendering).

## What was removed, and what was not

The two superseded **generations of copies** — `20261007_022645` (tracked, removed with `git rm`,
recoverable from commit `cd5c183`) and `20261007_115507` (never committed) — are gone, because the
naming rule makes them the same figures under a name the user has now rejected. **The four original
source files are untouched**, as instructed: `MCNS_validated_SMP227_network.html`,
`MCNS_validated_CB4091_SMP217_network.html` (re-drawn by their own scripts, previous bytes archived
per §3), `type_mapper-flow_network-20260928_113705-pptsafe.html` and
`type_mapper-mapping_graph-20261003_230026.html` — removal of those stays the user's call after
inspection.

---

# Third regeneration on the same day — and the grade lifts

The user asked again: *"regenerate again due to the vispath network updates."* Between the two runs
DROCAT moved `5a0f8f1 → 9382ed8` with **nine vispath commits** (shape-exact corner anchors for
round-rectangle and diamond, a throw-safe anchor style write, per-edge restyle isolation, orphaned
distance-from-node bypass normalization, the center-anchor badge seat, probability display/export
suspension, single-file inline-plotly heatmaps), and — the part that changes the article's
standing — **the working tree is now clean**: `provenance.json` reads `drocat_sha 9382ed8`,
**`drocat_dirty: false`** for all three scripts. §5 refused these figures a quotable grade while
`vispath.py` was uncommitted; that refusal is now discharged, so `41`, `42` and this generation are
quotable on `9382ed8`.

The chain ran end to end again (`41 --skip-move` → `42` → `43`), because the two validated
views are the sources of two of the four copies:

| Artifact | sha256 | Bytes |
| --- | --- | --- |
| `data/clock_validated_expanded/MCNS_validated_SMP227_network.html` (re-derived by `41`) | `d8ac1400c96f…` | 1.98 MB |
| `data/clock_validated_expanded/MCNS_validated_CB4091_SMP217_network.html` (re-derived by `42`) | `5a01158b2a59…` | 2.01 MB |
| `…/MCNS_validated_SMP227_network-20261007_165310.html` | `ff774dcca01d…` | 1.98 MB |
| `…/MCNS_validated_CB4091_SMP217_network-20261007_165310.html` | `764d6f1449bb…` | 2.01 MB |
| `figures/type_mapper-flow_network-pptsafe-20261007_165310.html` | `5a3cdd942b15…` | 2.01 MB |
| `figures/type_mapper-mapping_graph-20261007_165310.html` | `26d8644c3ae9…` | 2.12 MB |

`42`'s derived edge list reported **unchanged** for the fourth run in a row (`c774b2dba1a8…`), and
`41`'s moved input never re-entered the picture (`--skip-move`). Every gate reproduced: state ids
set-equal (9/9, 31/31, 14/14, 103/103), payload identity with the same recorded key delta (the new
backend emits a node `shape` key the 09-28 and panel exports lack) and the same node-order delta on
the mapping graph, 0 external references, and headless Chrome at ≤0.5 px of the inherited
positions with the rendered box inside 1320×822 (zooms 2.18 / 0.85 / 1.76 / 1.74; painted
167 / 198 / 268 / 379 kB).

**Nothing visible moved.** The two `figures/` copies' PNGs are byte-size equal to the previous
generation's within 2 bytes (371,012 vs 371,014; 265,389 vs 265,388) — those nine commits are
about anchor geometry and probability display, and none of the four baked states carries waypoints or
a probability metric, so the fixes are inert here. That is a measured statement, not an assumption:
it is why the copies were re-inspected as images rather than trusted to the gates.

The superseded generation `20261007_115648` was removed (tracked, so it stays in history as the rename target
of `20261007_165310`); the four original source files remain untouched.

---

# Generation ledger (this folder now spans four runs of one operation)

The backend kept moving the same day, so the operation ran four times. The rule that makes this
safe is `43`'s naming: one stamp per name, folded out and re-appended, so each run replaces the
generation rather than stacking a `-2026…-2026…` name.

| Gen | Stamp | DROCAT at run | Tree | SMP227 copy | CB4091/SMP217 copy | flow-network copy | mapping-graph copy |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `20261007_022645` | `b4ea351` | dirty | removed (double-stamped name, superseded by the rule) | ” | ” | ” |
| 2 | `20261007_115507` | `5a0f8f1` | dirty | never committed | ” | ” | ” |
| 3 | `20261007_115648` | `5a0f8f1` | dirty | removed as the rename source of gen 4 | ” | ” | ” |
| 4 | `20261007_165310` | `9382ed8` | **clean** | `ff774dcca01d…` | `764d6f1449bb…` | `5a3cdd942b15…` | `26d8644c3ae9…` |
| **live** | `20261007_173315` | `f1ebc7e` | **clean** | `d700e3e0b3e2…` | `ac170f2ec172…` | `1e63708d6cc2…` | `b0caab9d95f4…` |

Gen 5 exists because `2313913 feat(vispath): synched anchor drag across all selected edges` landed
after gen 4 (`41 insertions, 21 deletions` in `vispath.py`). The chain ran end to end again —
`41 --skip-move` → view `72d92b8b3f2b…`; `42` → view `c21f1afdd6e6…`, its derived list
byte-identical for the **fifth** run (`c774b2dba1a8…`); `43` → the four copies above. Every gate
reproduced unchanged: state ids set-equal 9/9 · 31/31 · 14/14 · 103/103, payload identity with the
same two recorded deltas (the backend's extra node `shape` key; the mapping graph's node order),
0 external references, positions ≤0.5 px, zooms 2.18 / 0.85 / 1.76 / 1.74, boxes inside
1320×822.

**What the update did and did not change, measured rather than assumed.** Diffing gen 5 against
gen 4 modulo the stamp: **61 page-code lines differ and 0 lines touch the graph payload** — the
delta is the help-table wording, the per-run `LAYOUT_STORAGE_KEY`, and the new anchor-drag
functions. The two `figures/` copies' screenshots are **byte-size identical** to gen 4's
(265,389 and 371,012 px PNG bytes). So the files grew ~1.26 kB of viewer code and the figure did
not move: the anchor work only becomes visible when a reader drags an anchor, which no baked state
in these four files does. Gen 4 was removed (tracked, so it survives as the rename source of gen 5);
the four original sources are still untouched.

## Follow-up the same evening: the retention rule (see `2026-10-07_type_mapper-network-view-backups/`)

The user then asked to **keep only the newest htmls by timestamp and archive the old ones**, with two
answers to the questions that raised: archive the **plain-named** views (so `41`/`42` adopt versioned
names too), and `git mv` the old HTMLs to `archive/` while the **cited `-layout-bak.json` files stay
in place**. So the sentence above — "the four original sources are still untouched" — is superseded:
the two plain-named `41`/`42` views and the two sources this run inherited from
(`type_mapper-flow_network-20260928_113705-pptsafe.html`, `type_mapper-mapping_graph-20261003_230026.html`)
are at `archive/2026-10-07_superseded/224622/`, each one `git mv` in history. Live set = the four
`20261007_173315` views plus their four layout backups.

**No pixels moved.** The archiving changed names and locations only. The live bytes are the four this
record grades (`d700e3e0b3e2…`, `ac170f2ec172…`, `1e63708d6cc2…`, `b0caab9d95f4…`); the plain-named
views they were drawn from (`72d92b8b3f2b…`, `c21f1afdd6e6…` for `41`/`42`, plus the two `figures/`
sources) travel to `archive/` with their digests unchanged, which is exactly why the source sha has to
be read **before** the move. The naming rule moved from this
script into `41` (`versioned_name` / `newest_view` / `archive_prior_generations`) so that `41` and `42`
file versioned names too and no family keeps a plain-named twin. Because `43` now resolves its source
with `newest_view()`, a future re-run inherits from the live generation rather than from a path that
no longer exists, and it archives the generation it replaces — the sha of the file it retires is taken
**before** the move.

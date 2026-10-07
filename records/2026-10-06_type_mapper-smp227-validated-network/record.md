# 2026-10-06 — the validated `SMP227` split as a Net-Viz network (`type_mapper-smp227-validated-network`)

**Asked for:** visualize `~/Downloads/SMP227_validated-edgelist.csv` through the
UI > Visualization > **Net-Viz** backend, styled like
`figures/type_mapper-flow_network-20260928_113705-pptsafe.html`, and **move the CSV** into
`data/clock_validated_expanded/` with the figure beside it. Mid-run the user replaced the style
source: *"please use the exported layout file for styling"*, naming
`figures/type_mapper-mapping_graph-20261003_230026-layout-bak.json`.

**Script:** `analysis/41_smp227_validated_network.py` (dry-run, then applied).
**Backend:** DROCAT's Net-Viz producer — `vispath_pkg/vispath.py :: VisualizePath` driven headless
through `visualize_network()`, i.e. the class `ui/runner.py` runs for the tab (`plot_path` →
`vp.visualize()`), minus the Sankey/heatmap/workbook, which were not asked for. The view state is
baked with §2.20's shared `data/clock_native_and_mapper/tier_ladders_render.py :: apply_on_load` —
imported, not copied. `drocat_backend.py` gained `VISPATH` because §1 lets no other module here
know a DROCAT path (the tab itself prepends it, `ui/runner.py:24`).
**Datasets:** `male-cns:v1.0` and `flywire_FAFB_v783` are only *read* here, to classify the nodes;
no mapper call was made.
**Provenance:** DROCAT `d2c2956`, branch `v4.5.0`, **`drocat_dirty: true`** — and the dirty set
includes `vispath-subproject/src/vispath_pkg/vispath.py`, the module that drew these pixels, so
§5 grades this a working figure, not a quotable one. Re-run after DROCAT commits to fix the grade.

## What the figure is

`SMP227` is one male-CNS `type` name covering six neurons, and `26` published one settled FAFB
letter for each. The edge list is that reading, drawn: `SMP227 → its six bodyIds → the two FAFB
clock types they settle to`. 9 nodes, 12 edges, every weight 1.

| band | nodes | hue (from the style file) |
| --- | --- | --- |
| the male-CNS `type` name | `SMP227` | `MCNS` `#1f77b4` @ 0.6 |
| the six male-CNS neurons | `84060 100133 105297 42274 94735 124307` | `MCNS` `#1f77b4` @ 0.6 |
| the FAFB letters they settle to | `s-CPDN3B` (3) · `s-CPDN3D` (3) | `FAFB` `#ff7f0e` @ 0.6 |

It is a restatement of the published table, not new evidence — which is why gate 2 exists (§Verified).

## Saved

| File | Where | Tracked |
| --- | --- | --- |
| the view (1.94 MB, offline) | `data/clock_validated_expanded/MCNS_validated_SMP227_network.html` | **yes** — `sha256 02bc897ab3b5…` |
| the edge list (12 rows, moved out of `~/Downloads`) | `data/clock_validated_expanded/SMP227_validated_edgelist.csv` | **yes** — `sha256 c797d4e96ebe…` |
| the working Net-Viz render the view was copied from | `data/raw/network_scenes/plot-network_smp227-validated-smp227_20261006_231108/` | no (§3, renders are ignored) |
| manifest (every sha, the imported style keys, the authored positions, the browser measurement) | `records/…/run_manifest.json`, `provenance.json`, this file | yes |

The destination is the one the user named, not `figures/`: `data/clock_validated_expanded/` is a
tracked deliverable folder (its two published CSVs are committed), and the figure belongs to that
table's reading, so it sits beside it. `git check-ignore` exits 1 on both new paths. The CSV was
**moved** (`shutil.move`, sha-verified before and after), so `~/Downloads` no longer holds it;
`09`'s CRLF note applies — the file arrived CRLF, `.gitattributes` stores `*.csv text`, so the
committed blob is LF and the recorded sha is the moved bytes'.

## Style: imported from the exported state, never retyped

`type_mapper-mapping_graph-20261003_230026-layout-bak.json` is the viewer's own `network-state` v2
export of the arranged mapping graph (103 nodes, exported today at 14:36:46Z). Everything this
figure claims visually is read out of it by key, and the run refuses if a key is absent:

* **group hues + node alpha** — its `groupDefaults`: `MCNS #1f77b4`, `FAFB #ff7f0e`, each at
  `opacity 60`. Those are also the deck's per-dataset brain hues (`04.BRAIN_MESH_HEX`), so the
  figure now agrees with the plates as well as with the mapping graph.
* **node geometry** — the modal `nodeGeometry` pair, **45 × 20 px on 88 of its 103 nodes** (the
  larger 50/55/75 are hand-sizes on longer labels; every label here is short).
* **edge base** — its `edgeStyles`, measured **uniform**: `rgb(100,116,139)` @ 0.6 on all 85. A
  non-uniform file would have refused the run, because a per-edge colour would then be authored,
  not inherited.
* **style knobs** — its `globalStyles`: `nodeShape round-square`, `nodeSize 30`, `edgeWidth 3`,
  `fontSize 8`, `edgeLabelFontSize 9`, `arrowSize 4`, `edgeWidthScale log_e`, `metric weight`.
* **not imported:** its 26 hand-set orange borders (15 BANC / 10 MCNS / 1 FAFB — a highlight on
  that figure) and its `spacingX/spacingY/rotation`, which describe a 103-node arrangement.

**Colour is dataset side, as in that file.** Its node ids are `<id>|<dataset>|<type>` and every
male-CNS-side node is `MCNS`, so the type name and its six neurons share the blue and are told
apart by label and band, not by hue. The earlier cut of this run keyed three hues off the
flow-network figure (`MCNS` / `MCNS_node` / `FAFB`); the user's second instruction supersedes it,
and the record says so because the two readings differ visibly.

**Why a state is baked at all.** The cited flow-network figure and a fresh Net-Viz export are not
the same template generation, and the difference is behavioural: the 09-28 file's init ends with
`cy.fit(null, 50)`, while the current template replaced that with *"no auto-fit on load: the page
opens at 100% zoom"* and forces `config.fit = false` on every layout. Measured on the first
export, which passed every numeric gate: the async dagre layout lands the nodes at
x ∈ [20, 470], y ∈ [20, 300] **after** the premature fit, so the view sits at zoom 5 centred on
the model origin and the page opens **empty**. A screenshot proved it; no count did.
So this run authors three origin-centred bands (the type name at −150, the neurons at 0 spaced
90 px — the template's own default inter-node gap — the letters at +150 under their members) and
bakes them with §2.20's helper, plus `zoom: 1.0` because the template's leftover zoom is not a
value a reader can predict. The arrangement is therefore in the file, which is what AGENTS.md §7
already demands of a figure whose layout would otherwise live in one browser's localStorage.

## Verified

* **gate 1–3 (the graph is the table).** The list holds exactly one male-CNS type node; its six
  bodyIds are set-equal to `MCNS_validated_245.csv`'s `type == SMP227` rows; each neuron→letter
  edge equals that row's `settled_type` (3 → `s-CPDN3B`, 3 → `s-CPDN3D`); the fan-out from
  `SMP227` covers all six; and both letters are §0 `circadian_clock` types, re-derived from
  `flywire_FAFB_v783` rather than trusted from `AGENTS.md` §0's prose.
* **gate 4 (the weight caveat, carried from `09`).** All twelve weights are 1, so link width is
  schematic and **no flow quantity may be read off this figure**.
* **gate 5 (the style file really says it).** Uniform edge base checked before use; both group
  labels present in `groupDefaults`; modal geometry counted, not assumed.
* **gate 6 (the rendered payload).** 9 nodes / 12 edges survive the renderer unchanged; every
  node's `color` is its group's imported hue; every node carries the same non-circle `shape` key
  (vispath emits it only when something is not a circle, so its presence is the round-square
  proof); every edge's base is `#64748b` = `rgb(100,116,139)`; **0 external `<script src>` /
  `<link href=http>` references**, the property that makes the cited `-pptsafe` copy render
  offline and PowerPoint-embeddable.
* **gate 7 (what the viewer shows, measured in headless Chrome over the filed bytes).**
  All 9 nodes at the authored positions within 0.5 px (the layout did **not** move them), nothing
  hidden, fills `rgb(31,119,180)` / `rgb(255,127,14)` at opacity 0.6, shapes
  `round-rectangle`, sizes 45 × 20 px, edges `rgb(100,116,139)` @ 0.6, and the graph box
  (495 × 320 model px at zoom 1) inside a 1320 × 822 canvas with 60 px of margin — i.e. the page
  **paints** the figure on open (141 kB PNG), which is the check the first export failed.
* **the move.** SHA-256 identical before and after; a destination file with different bytes would
  have refused rather than been overwritten (§3).
* **the style source is committed, not just present.** The state file sits modified in the working
  tree (the user re-exported it at 14:36:46Z today, 136 lines changed), so every key this figure
  read was re-measured against `HEAD`'s copy too: `MCNS #1f77b4`/`FAFB #ff7f0e`/`BANC #2ca02c` at
  opacity 60, `nodeShape round-square`, `nodeSize 30`, modal geometry **45 × 20 on 88 nodes**,
  uniform edge base `rgb(100,116,139)` @ 0.6 — **all five identical in both generations**. What the
  re-export moved is the 103-node arrangement (positions, zoom/pan), which `41` never reads. The
  figure's style therefore reproduces from committed bytes; the manifest cites the working file's
  sha (`1eacbe776ad4…`) because that is what the run opened.
* **`python -m pyflakes`** clean over the script after every edit — the lesson of §7's
  "a gate that never ran is not a gate".

## What the run got wrong before it got it right (measured, same day)

Three of the seven gates fired on this script's own code, and each one was a bug the numeric
checks could not see:

1. `sha256(el_path)` ran after the move while `el_path` still named the emptied `~/Downloads`
   path → `FileNotFoundError` **after** the CSV had moved and the view had been filed. A path the
   run itself retires must be re-pointed at the moment it is retired.
2. `edges.itertuples()` rows are namedtuples, so the manifest's `d["target"]` raised
   `TypeError` — again after the move, again with the deliverable already written.
3. `"#{:06x}".format(100, 116, 139)` produced `#000064`: one placeholder, three arguments. The
   gate caught it because it compared the *expected* hex against the measured `#64748b` — the
   style had applied correctly and only the checker was wrong, which is the worst kind of failure
   to leave in (it reports a defect in the artifact).
4. The colour comparison normalised `rgb(31, 119, 180)` with spaces while cytoscape reports
   `rgb(31,119,180)` — a gate that would have refused a correct figure.
5. And the one no gate existed for yet: the blank canvas. Added as gate 7.

Each partial output was deleted and the run repeated from a clean state (the CSV restored to
`~/Downloads`, byte-verified), so the record's manifest describes ONE run that did everything.

## Next steps

* Re-run `analysis/41` on a committed DROCAT head to lift `drocat_dirty` (§5) — the renderer
  module itself is in the current dirty set.
* The figure has no caption of its own yet; if it becomes an article figure it needs the
  uniform-weight caveat and the "colour = dataset side" reading stated.
* `09` remains the ingest path for a Net-Viz **run folder** (shape A) and for a panel export
  (shape B). This is a third shape — a headless Net-Viz render from a curated edge list — and it
  lives in `41`, not `09`, because nothing here is ingested from DROCAT's output root.

## Follow-up (2026-10-07): the view is filed under a versioned name

The deliverable cited above as `MCNS_validated_SMP227_network.html` is now
`MCNS_validated_SMP227_network-20261007_173315.html` (live, quotable — re-run on a clean DROCAT
`f1ebc7e`), with its layout backup beside it; the plain-named file this record filed is at
`archive/2026-10-07_superseded/224622/data/clock_validated_expanded/`. `41.versioned_name()` folds
every timestamp out of the stem and `41.archive_prior_generations()` retires the generation a re-run
replaces, so the family keeps one live view and one stamp. Nothing about the graph changed: the edge
list, the §0 letter gate and the headless-Chrome measurement are the same code path, and the live view
`d700e3e0b3e2…` differs from the archived `72d92b8b3f2b…` in **six lines and none of them payload**
(measured by diffing the two files with the stamp normalised) — the run-derived `LAYOUT_STORAGE_KEY`
and `graphName`, and the baked state's `zoom`/`pan`, which `43` deliberately does not inherit so the
baked fit supplies the framing.

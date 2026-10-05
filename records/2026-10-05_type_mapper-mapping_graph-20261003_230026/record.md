# 2026-10-05 — the mapping graph re-exported on the curated re-baseline (`type_mapper-mapping_graph-20261003_230026`)

**Asked for:** replace the downloaded pair — `~/Downloads/clock_neurons_mapping_network-v1.html` +
`~/Downloads/clock_neurons_mapping_network-layout-compact-v2.json` — for the 2026-09-28 pair in
`figures/`, archive what it replaces, and index the result.

**Command:** `python analysis/09_bridge_flow_network.py --network-html
~/Downloads/clock_neurons_mapping_network-v1.html --layout
~/Downloads/clock_neurons_mapping_network-layout-compact-v2.json --kind mapping_graph --layout-dest
figures` (dry-run first). `--layout-dest` is this run's own addition: shape B previously filed the
saved layout only as a `user_data/` curated input, and the user asked for the pair to sit beside the
view — which is where the 09-28 viewer wrote its copy anyway. The gate, the copy-then-re-hash, the
refuse-on-differ and the manifest are the machinery shape A already runs, so nothing here is
hand-carried.

## What the file is

Its title is **`Mapping graph`** and it is a cytoscape page — the type-mapping **panel's** composed
multi-pair export, `mapping_graph_<stamp>.html`, written by
`src/comparison/mapping_visualization.py:3071 render_composed_mapping_html`. It was renamed on
download, so the download name is not the producer's name and the export carries no stamp inside:
`20261003_230026` is the HTML's **own mtime** (2026-10-03 23:00:26) and the layout's save is
2026-10-04 03:39:07 (its embedded `2026-10-03T19:39:07.072Z` is the same instant at UTC+8) —
**4 h 38 min 41 s after the export**. Both facts are in `run_manifest.json`.

## Census (read out of the `elements = { nodes, edges }` block, not out of a docstring)

**103 nodes** keyed `<pair-index>|<dataset>|<type>` — FAFB 21 (prefix `1`), male-CNS 40 (`0`),
BANC 42 (`2`) — and **85 edges**. The node set is *identical* to the archived 09-28 figure's:
symmetric difference 0 either way. The edge count is the only structural move.

## Why 85 where the 09-28 figure drew 87 — and why no node left the graph

The two edges this figure does not draw are FAFB `s-CPDN3A → BANC CB3612` and FAFB
`s-CPDN3D → BANC CB1791`. In the 09-28 mapping export these two letters and those two BANC names
form a **2×2 cross** of `valid_split_evidence` rows (`A→CB1791`, `A→CB3612`, `D→CB1791`,
`D→CB3612`); in the curated re-baseline the cross is **2 rows** (`A→CB1791`, `D→CB3612`). What the
re-baseline dropped was a *duplicate partner*, not a type — each BANC name is still on the graph, on
exactly one FAFB letter — and the only `dataset_info` tooltips that changed are those four nodes.
That is why the census moves 87 → 85 while 103 nodes hold.

The remaining 85 are exactly what the article already cites:

| Side | graph edges | published pair table (`15`) | diff |
| --- | --- | --- | --- |
| FAFB → BANC | 42 | `data/clock_mapped/fafb_clock_to_banc_v888.csv` — 42 pairs, 42 target types, 198 claimed / 205 valid ids | 0 |
| FAFB → male-CNS | 43 | `data/clock_mapped/fafb_clock_to_mcns_v1_0.csv` — 43 pairs, 40 target types, 204 claimed / 219 valid ids | 0 |

The same 85 also equal the pair sets of `mapping_…_curated_20261003_192339.csv` in both directions,
and `…_curated_20261002_234058.csv` gives **the same 85** — so the figure cannot distinguish those
two generations, and its stamp is the export time, not a mapping generation. Cite the pair table if
the generation matters.

**Basis unchanged: this is the reach tier, not the claim tier.** BANC's 42 type names is the count
`docs/AUTO_TYPE_MAPPING.md` gives as reach `205(42 types)` against claim `198(39 types)`, and the
09-28 record's argument carries over untouched because the node set is untouched. Never caption
these type counts as claim counts (§9, ARTIFACT_INDEX §3).

## Saved

| File | Where |
| --- | --- |
| the view (2.01 MB) | `figures/type_mapper-mapping_graph-20261003_230026.html` — SHA-256 `d62f40a5f642…` |
| the arranged layout, 103 keys, saved 4 h 39 min after the export (80 KB) | `figures/type_mapper-mapping_graph-20261003_230026-layout-bak.json` — SHA-256 `0ad6a2c9b7f9…`, **byte-identical to the source download** |
| manifest + provenance | `records/2026-10-05_type_mapper-mapping_graph-20261003_230026/` |

`09`'s shape-B gate extracts the node ids embedded in the HTML and refuses the pair unless they
equal the layout's keys: measured **103 = 103, zero diff either way**, and `09` re-hashed both files
after copying. A re-run is a no-op that re-hashes (verified).

## View and layout are two coordinate spaces, so the pair is not redundant

The exported HTML does embed a position for all 103 nodes, but those are the auto-layout grid at
export time: `x ∈ {0 ×40, 1200 ×21, 2400 ×42}` — one column per dataset — and `y` in multiples of
70. The layout JSON holds the person's arrangement in canvas coordinates. Measured agreement between
a view's embedded positions and its own saved layout: **0 of 103 identical, in both generations**.
So the JSON is still the only thing that re-opens the graph as it was arranged, and the honest gate
`09` can run on the pair is node-key identity, not position.

Against the archived 09-28 arrangement, all **103 keys moved**, and the name (`compact-v2`) says
why: the new box is smaller. x `−347.4 … 294.6` (width 642.0) against `−348.8 … 452.0` (800.8);
y `240.0 … 560.0` (height 320.0) against `86.0 … 564.5` (478.5). Same graph, tighter frame.
The two HTMLs' own embedded positions differ on 56 of 103 nodes and agree on 47.

## Superseded: the whole 09-28 generation

`git mv` into `archive/2026-10-05_superseded-mapping-graph/`, mirroring each original path, one
rename per file in history and nothing deleted:

- `figures/type_mapper-mapping_graph-20260928_113626.html` and
  `figures/type_mapper-mapping_graph-20260928_113626-layout-bak.json`
- `user_data/type_mapper_mapping_graph_20260928_113626_layout.json`
- `records/2026-09-28_type_mapper-mapping_graph-20260928_113626/` (record, manifest, provenance)

§3 keeps the main folders to the newest product and §5 keeps a superseded product's record out of
`records/`; `records/README.md` carries the redirect with the reason. The archived record's own
readings — the reach-basis argument, the 09-28 census — are still true of the file it describes,
which is why it moved rather than vanished.

**This generation's pair shape:** the arranged layout sits **beside the view in `figures/`** and
there is no `user_data/type_mapper_mapping_graph_*` file any more. The two `user_data` bridge inputs
(`type_mapper_bridges_{edgelist.csv,layout.json}`) are untouched. `ARTIFACT_INDEX.md` §2.4/§2.5 and
AGENTS §7 row 09 record the shape, so the next reader does not hunt for a `user_data` layout that
`--layout-dest figures` deliberately did not write.

## Verified in a browser — the pair, not just the file

Served over `http://127.0.0.1:8747/` from `figures/` (§7's note: macOS TCC can deny `file://`), then
measured two ways, because the two browsers here differ in what they can prove:

- **The view draws** — in a real Chrome window: the page's own status bar reads
  **`103 nodes, 85 connections`** with the legend `BANC banc_v888 · FAFB flywire_FAFB_v783 ·
  MCNS male-cns:v1.0`, and the three columns render at x 0 / 1200 / 2400. That is an independent count
  from the app, agreeing with the `elements` block parsed above. On first open the grid runs past the
  fold — that is the *unarranged* export state, not a defect, and the next bullet is the fix for it.
- **The layout re-arranges it** — the live cytoscape model, measured before/after:
  `applyNetworkState(<bundle>.state)` moves **103 of 103** nodes onto the saved positions and restores
  `zoom 1.3495` (saved value 1.3494910367360102); the same call with the **outer bundle** moves
  **0 of 103** and raises nothing. The viewer's own import path is
  `if (importData.state) { applyNetworkState(importData.state); }`, so a reader who clicks Import gets
  the arrangement — but only the `state` member is authoritative, and a hand-fed bundle fails silently.
  Before any import **0 of 103** positions match, which is the measurement behind "the view is not
  re-openable as seen without its layout".
- The bundle's legacy `layout` position map agrees with `state.positions` on **all 103** ids
  (0 mismatch, no key diff either way), so the v1 fallback path the importer mentions is not a second
  answer to the same question.

Environment caveat, stated because it fakes a pass: the in-app connector tab measures
`window.innerWidth = 0` (a 0×0 frame), so every *canvas* number there is meaningless — the drawing
check above is from the real window, and the connector tab was used only for model-level position
counts, which do not depend on the viewport.

## Not established / not quotable

- `provenance.json` reads `drocat_dirty: true` (DROCAT `617479d`, branch `v4.5.0`), so §5 grades this
  a working figure, not a quotable one — even though the run computes nothing but a copy and a gate,
  and §8's lesson is that the flag does not grade *which* files were dirty.
- male-CNS's 40 is still not graded claim-vs-reach: the published split covers BANC only. Carried
  over from the 09-28 record, not resolved here.
- Two working-tree facts at run time, both measured: the `data/type_mapping` mapping CSVs the pair
  comparison above reads are modified by a sibling session, **line-endings only**
  (`git diff --ignore-cr-at-eol -- data/type_mapping` is empty), so the 0-diff result stands; and
  `figures/type_mapper-flow_network-…-pptsafe.html` + `figures/_bowtest.html` are that session's
  untracked files, not touched by this run.
  *Follow-up, later the same day:* `_bowtest.html` was deleted as a scratch duplicate and the
  `-pptsafe.html` was committed as the offline re-save of the 09-28 flow-network view — same 14
  nodes and 44 edges, all CDN libraries inlined; `ARTIFACT_INDEX.md` §2.4 carries the measurement.

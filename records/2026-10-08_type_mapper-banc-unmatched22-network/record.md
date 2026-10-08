# 2026-10-08 — `46`: the 22 curated BANC `unmatched` neurons as an edge list and one network

**Question.** `22` draws these 22 neurons as skeletons and `16` publishes their dispositions as a
tenth column, but the curation itself has never been stated as a graph: which BANC cell the volume
calls each neuron, and what the revalidation left it settled on. `42` does exactly that for the
male-CNS side. This run is the BANC mirror — `native type <- bodyId -> mapped type` for the 22
coded rows, with the right-hand node spelled out per the user's instruction: the letter for a
retype, the named non-clock cell with a `(non-clock)` suffix, `unknown (non-clock)` where nothing
clock-like was named, and `fragments` where the trace is not a cell.

**Script.** `python analysis/46_banc_unmatched22_network.py --stamp 20261008_200855` — one render
through `41`'s imported Net-Viz path, one headless-Chrome gate. `41`'s render/bake/gate functions
are imported, never copied; `41.read_style_state` gained a `groups` argument so this figure can ask
the SAME style file for its `BANC` hue rather than have a hue typed in.

**Versions.** `banc_v888` and `flywire_FAFB_v783`; DROCAT `8dab1c0`, **`drocat_dirty: true`** →
a working figure, not a quotable one (§5). The dirty set at run time was
`src/comparison/{comparison_analyzer,label_mapper,metrics}.py` and two tests — none on the
`vispath_pkg` import path, but §5 grades the tree, not the diff.

## What the figure is

48 nodes / 44 edges, every weight 1 (so link width stays schematic, `09`'s caveat):

| part | count | what it is |
| --- | --- | --- |
| BANC native types | 15 | the volume's own `type` for each of the 22 (`DN1pA`, `SMP530`, `SMP532a`, `CB1215`, `CB1791`, `SMP229`, `CB2568`, `CB1709`, `CB2438`, `CB3508`, `CB3449`, `CB3764`, `CB3765`, `CB2989`, `CB2901`) |
| neurons | 22 | the bodyIds `16`'s roster marks with a `match_annotation` token |
| §0 letters | 5 | `DN2`, `DN1pC`, `DN1pD`, `s-CPDN3A`, `s-CPDN3D` — the six `retyped_clock` neurons settle here (`DN1pD` takes two) |
| non-clock names | 4 + 1 | `SMP202 (non-clock)`, `SMP531 (non-clock)`, `CB0386 (non-clock)`, `SMP344a (non-clock)`, and `unknown (non-clock)` for the two exclusions that named nothing |
| `fragments` | 1 | the ten `f` rows, one node, ten edges |

Colour is dataset side as `42` does it — **BANC `#2ca02c`** for a native type and its neuron,
**FAFB `#ff7f0e`** for a settled letter — with the two failure classes kept in their own ink as the
user asked: **`fragments` `#d62728`** and **non-clock `#7f7f7f`**. All four hues are imported:
BANC/FAFB from the exported view state's own `groupDefaults` (which carry exactly
`04.BRAIN_MESH_HEX`'s dataset hues), the two failure hues from `22.GROUP_HUE`, which is the same
ink the deck's portrait pages already use for those dispositions. Node alpha 0.6 comes from the
state too.

## The gates, and what each one is for

1. **The 22 are set-equal across three sources** — `16`'s roster rows carrying a token, the curated
   file's coded rows, and `27`'s manifest (`removed_rows` 16 + `retained_retyped_rows` 6, disjoint).
   A figure that cited a different 22 than the table was built from would be reviewing another
   curation.
2. **The token is re-derived, not read**: `16.token_for(code, human_verified_type)` must equal the
   roster's `match_annotation` on all 22, and the census must equal `16`'s published
   `dispositions_by_token` (fragments 10, retyped 6, excluded 6). AGENTS §9: a consumer that reads
   the letter map instead of the token is a bug.
3. **All 22 are `claimed` roster rows** — the miss is inside the claim set, which is what makes
   this figure about the mapping rather than about the pool.
4. **A retype is drawn only if the published table keeps it**: each of the six settles on a §0 type
   re-derived from `flywire_FAFB_v783`, equal to `27`'s `human_verified_type` AND
   `settled_type_in_this_table`, and present in `35`'s `BANC_validated_198.csv` with that
   `settled_type`. The rejected mapper letter is gated against `27`'s `mapper_type_rejected` and
   rides in the hover.
5. **An exclusion is drawn only if the table removed it**: all 16 fragments+excluded ids are
   ABSENT from `35`, and the four non-clock names equal `16`'s manifest
   `human_verified_nonclock_names` plus the `(non-clock)` tag, verbatim against the curated file.
6. **A fragment names nothing** (`human_verified_type` empty on all ten).
7. **The native type agrees** between `16`'s column and the BANC index for all 22.
8. **No label means two things**: the native-type set and the outcome set are disjoint, so no two
   nodes collapse. This is measured, not assumed — BANC and FAFB both carry `DN1p*` names, and the
   right-hand column here holds `DN1pC`/`DN1pD` while the left holds `DN1pA`. The homonym is a
   caveat, not a crash: a future row could collide, and then the gate fires.
9. **Payload and browser gates imported from `41`**: 48 nodes with the four hues, one shape family,
   the state's edge base, 0 external references; then headless Chrome over the filed bytes —
   positions ≤0.5 px, fills/alpha/sizes as authored, the rendered box inside a 1320×822 canvas.

## The layout, and the gate that caught a first draft

`banc_layout()` puts the neurons in three disposition bands (the order `22.GROUP_ORDER` gives, so
the fragments band sits where the deck's fragments panel sits), each band in sub-rows of up to 5 at
104 px; the 15 native types form a left column and the 11 outcome nodes a right one, each resolved
to a 44 px minimum pitch about the mean height of its own neurons.

Two failures were caught before anything shipped:

* **`resolve_column` did not advance its cursor.** The first version compared each requested height
  against the previous *request* instead of the previous *placement*, so the five retyped letters —
  which all want the middle of the same band — stacked on one y. The overlap gate reported 6
  colliding pairs; the run refused, the fix is one line, and the gate now reports 0.
* **A size check cannot see a label.** `42`'s 70 px gap was chosen for its own figure, and copying
  it here put 18-digit bodyId labels on top of each other — visible only in a screenshot, because
  the browser gate measures node BOXES (45×20), not the text the viewer paints. The gap is now
  gated on a measurement: `measure_label_px()` asks headless Chrome's canvas
  (`measureText`, the engine the renderer uses) how wide the widest label is at the style file's
  own `fontSize` of 8 px. Measured: **`720575941434192910` = 80.1 px**, so `GAP_X` 104 and
  `SIDE_DX` 250 clear it with 14 px of air, and the run refuses if either constant stops clearing
  it. The authored zoom solves to 1.0 and the browser opens at 1.10 with the fit on
  `121..1179 × 61..761` inside the canvas.

## Reading rules for a caption

* The six retyped neurons are drawn on the letter the **curator verified**, not the one the mapper
  claimed — the two differ in all six cases (e.g. `DN1pA`→`DN2`, `CB1709`'s `s-CPDN3C`→`DN1pD`),
  and the rejected letter is in the hover.
* The other sixteen are **removed** from the published table. Colour is the only thing on the page
  that tells kept from removed, so the legend must travel with any crop.
* `fragments` is one node shared by ten neurons: it says the trace is not a cell, not that ten
  neurons are the same thing.
* Every weight is 1 → no flow quantity may be read off link width.
* This is a restatement of `16`'s tenth column and `27`'s certified split, not new evidence.

## Files

* `data/clock_validated_expanded/BANC_unmatched22_validated_edgelist.csv` — 9,244 B,
  `sha256 f82dc13c6c8e…`, 44 edges / 48 nodes, columns as `42`'s
  (`source,target,weight,source_group,target_group,edge info,source info,target info`).
  Deterministic: a second run reported `unchanged — the derivation is deterministic`.
* `data/clock_validated_expanded/BANC_validated_unmatched22_network-20261008_200855.html` —
  2,024,323 B, `sha256 f6cc28ff3d25…`, offline, versioned through `41.versioned_name` (one stamp,
  and a re-run archives this generation).
* working render `data/raw/network_scenes/plot-network_banc-unmatched22_20261008_200855/`
  (git-ignored).

## The backup, and the generation that was deleted

`44`'s `FAMILIES` now names this view, so it carries the same single layout backup as the other
four: `BANC_validated_unmatched22_network-20261008_200855-layout-bak.json` (35,872 B,
`sha256 215b1159f9e6…`), restore-gated in `records/2026-10-08_type_mapper-network-view-backups/`.
Adding the family is what made `44` run its layout-only default for the first time, and that run
found three defects in the path yesterday's retention commit had left unexecuted.

The first render of this figure (stamp `20261008_200333`, `sha256 7dbfe75b1470…`) used `42`'s
70 px gap and put the bodyId labels on top of one another. It was **deleted**, not archived: never
committed, and its only defect was legibility — an archived copy would suggest a figure someone
might cite.

---

# 2026-10-08, second pass — the mapped FAFB types join as an upstream layer

**Asked for.** "This edge list file should have mapped FAFB types as upstream sources of the BANC
native types, added as one more layer of nodes. Then update the visualized network too." The three
columns became four: `mapped FAFB type → native type ← bodyId → outcome`. The figure can now be read
as the mapping's own claim and the curation's answer to it in one frame, which is what the earlier
version could only carry in a hover.

**Script.** `python analysis/46_banc_unmatched22_network.py --stamp 20261008_214500`, then
`python analysis/44_export_network_backups.py` over the whole family set. DROCAT `36ad234`,
**`drocat_dirty: true`** → a working figure.

**56 nodes / 59 edges**: the 8 mapped FAFB types on **15 pair edges**, then the same
15 native + 22 neurons + 11 outcome nodes on the same 44 edges. The `48`-node generation is at
`archive/2026-10-08_superseded/214353/data/clock_validated_expanded/` — its CSV, its view and **its
layout backup**, moved by one `git mv` each with their shas taken before the move
(`f82dc13c6c8e` / `f6cc28ff3d25` / `0dddcf22fd8f`, the three digests the pass above cites, so an old
citation still resolves to bytes that exist).

## The two decisions, and the measurement behind each

**One edge per (FAFB type, native type) pair, not per neuron.** Aggregating is what the data
licenses: 15 native types give exactly 15 distinct pairs, so no native type is ever claimed by two
letters and a pair edge hides nothing. The witness bodyIds ride in `edge info`
(`s-CPDN3A → CB1791` carries five, `s-CPDN3D → CB3508` two), and the run **refuses** if a native
type ever starts carrying two letters — at which point the aggregation rule would be merging two
different claims and the witnesses would have to become per-neuron edges.

**The upstream labels carry a `(mapped)` suffix.** vispath paints a node's **id** as its label
(`custom_labels` is an edge-only feature, checked in `vispath.py`), so a shared string draws as ONE
node — the trap gate 8 already refuses. Measured before suffixing, the eight claimed letters collide
with:

| collision | names | why it would have merged |
| --- | --- | --- |
| claimed vs BANC **native** | `DN1pA` | BANC calls neuron `720575941442027983` `DN1pA` and FAFB's `DN1pA` claims it — two adjacent columns, one green one orange, one node |
| claimed vs **settled** | `DN1pC`, `s-CPDN3A`, `s-CPDN3D` | each is claimed for one of these neurons AND verified by the curator for another |

The suffix costs no geometry: `s-CPDN3C (mapped)` measures **76.0 px** against the 18-digit bodyId's
**80.1 px**, so `GAP_X` 104 and `SIDE_DX` 250 stay as they are and only one more `SIDE_DX` of width
is added. The solved zoom is 0.99 and the browser opens at 0.96 with the rendered box on
`78..1241 × 105..717` inside 1320×822. Gate 8 is now three-way (native / outcome / mapped) and the
manifest publishes the raw collisions the suffix prevents, so the next reader sees why it exists.

## What the new layer is gated to

The upstream edge is not inferred from `16`'s column, which is the adoption **∪** all-valid union
(§9). It is re-read from `15`'s published pair table, `data/clock_mapped/fafb_clock_to_banc_v888.csv`:

1. every claimed letter appears in that pair's `claimed_body_ids` for each witness — a pool reach
   may not be drawn as a claim;
2. no witness neuron is claimed by two FAFB clock types at all (measured: none; a double claim here
   would refuse the run and belong in `47`'s rival-frame figure instead);
3. **`15`'s own `target_type` for that pair equals the BANC native type the edge points at** — all
   22 agree, so the arrow is the mapper's published statement about a type, not this script's
   reading of an annotation;
4. each letter is in §0, re-derived from `flywire_FAFB_v783`.

The `native → neuron` edges also gained the claim in their hover (`claimed by FAFB s-CPDN3A`), and
the six retyped neurons now show their rejected letter as a node one column to the left instead of
only as text — `DN1pA → DN1pA → 720575941442027983 → DN2` reads as a same-named claim that the
curator answered with a different cell.

## Files (this pass)

* `data/clock_validated_expanded/BANC_unmatched22_validated_edgelist.csv` — 14,452 B,
  `sha256 7729f64dad6d…`, 59 edges / 56 nodes.
* `data/clock_validated_expanded/BANC_validated_unmatched22_network-20261008_214500.html` —
  2,038,146 B, `sha256 4e959f61978d…`, offline.
* `…-layout-bak.json` — 43,049 B, `sha256 3a899931fd74…`, restore-gated for all 56 nodes
  (`records/2026-10-08_type_mapper-network-view-backups/`).
* `run_manifest-20261008_200855-first-pass.json` — the previous generation's manifest, restored from
  git after this run's `be.new_record` overwrote it: the record topic is date-keyed, so a second run
  of one topic owns one manifest (the same trap `44` hit the same evening). The file is kept under
  its generation name rather than lost.

## Superseded on 2026-10-09 by the reversed-arrows cut — where the bytes above now live

The user then asked for the two left-hand hops to point the other way, so the generation this record
documents retired as ONE group — `BANC_unmatched22_validated_edgelist.csv` (`7729f64dad6d…`),
`BANC_validated_unmatched22_network-20261008_214500.html` (`4e959f61978d…`) and its
`-layout-bak.json` (`bf24aefcd3ff…`) — into
`archive/2026-10-09_superseded/020952/data/clock_validated_expanded/`, each byte re-hashed against
`git show HEAD:` and equal, so the digests cited above still reach the bytes they named. §3 is why
the list moved rather than being rewritten: a filed export is written once.

Nothing in the **curation** changed. The same 22 neurons, the same four columns, the same 59 edges,
the same `(mapped)` suffix and the same hues — what changed is which end of each line carries the
head: `native → mapped FAFB` and `neuron → native` instead of the reverse, with the outcome hop
still flowing right, so the neuron is the subject of the figure rather than its product. The
successor also grew gate 10, which counts the arrows in the rendered payload — the property every
gate described above is blind to. See
`records/2026-10-09_type_mapper-banc-unmatched22-network/`.



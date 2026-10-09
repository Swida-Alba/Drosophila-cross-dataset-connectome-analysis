# 2026-10-09 — `46`: the BANC 22-unmatched arrows reversed — the neuron is the subject

**Question.** "Reverse the direction of these edges: 1. source FAFB type (mapped) → BANC native
type; 2. BANC native type → BANC bodyId." Cited against both the CSV and the live view, so the
reversal had to land in the list and in what the viewer paints.

Both classes were named by their **current** direction, so the target was the opposite of each:
`BANC native type → mapped FAFB type` and `bodyId → BANC native type`. The third class
(`bodyId → outcome`) was not named and stays as it was.

Before assuming, I measured the live view rather than trusting the CSV or the prose in
`AGENTS` row 46, which disagreed with each other: row 46 documents
`mapped FAFB type -> native type <- bodyId -> outcome`, while the filed CSV's rows read
`CB1709 -> 720575941569161006`, i.e. native → neuron. All 59 rendered edges travel left→right, so
the CSV was the truth and the row's middle arrow was written backwards. The reversal also settles
that discrepancy: the figure now genuinely is
`mapped FAFB type <- native type <- bodyId -> outcome`.

**Script.**

```
python analysis/46_banc_unmatched22_network.py --stamp 20261009_021500
python analysis/44_export_network_backups.py            # the whole family set, seven views
```

**Versions.** `banc_v888` and `flywire_FAFB_v783`; DROCAT `287c630`, **`drocat_dirty: true`** →
a working figure, not a quotable one (§5). The dirty set is three `src/comparison/` files a sibling
session has uncommitted; the grade is on the tree, not on the file.

## What changed: 59 edges, same 56 nodes, same positions

| file | digest |
| --- | --- |
| `BANC_unmatched22_validated_edgelist.csv` | 14,829 B, `3c36218bf5c2` (was `7729f64dad6d`) |
| `BANC_validated_unmatched22_network-20261009_021500.html` | 2,039,598 B, `22c13acb3285`, offline |
| its `44` backup | 43,049 B, `1a5b75a06711` |

**Directions as rendered, counted in the payload by kind pair** — 15 `native → mapped FAFB`,
22 `neuron → native`, and 22 `neuron → outcome` (6 clock letters + 10 fragments + 6 non-clock).
Node ids, groups, hues, positions and the fit are unchanged: 56 nodes at the authored positions
≤0.5 px, four fills at 0.6, one edge colour, zoom 0.96 with the rendered box on 78…1241 × 105…717
inside 1320 × 822.

**The columns did not move, and that is the arrangement the reversal needs.** With the neuron as the
subject, its edges radiate: left to its own BANC name and on to the FAFB letter that claimed it,
right to whatever the revalidation left. The neuron band already sits between the two side columns,
so the reversed chain reads outward from the middle without a single edge crossing the page
backwards. Mirroring the columns instead would have put the two leftward hops on a collision course
with the rightward one.

The hover columns followed the endpoints, because `source info` must describe the source: the pair
edge now carries BANC's own name and its neuron count in `source info` and the mapped letter's
claim census in `target info`, and each `edge info` is written from the arrow's tail
(`BANC's own name is claimed by this FAFB flow; letter:…; witnesses:…` /
`BANC name of this neuron:CB1709; claimed by FAFB s-CPDN3C; disposition:retyped_clock`). The
witness bodyIds, the `(mapped)` suffix and every gate behind them are untouched.

## The gate this round needed, and the bug in its first version

A direction is invisible to every existing check in this family: the payload gate compares node ids
and edge counts, the browser gate compares positions, fills, shapes and sizes, and the fit cannot
tell which end an arrowhead sits on. So `46` grew **gate 10**, which counts the rendered edges by
`(kind of source, kind of target)` and refuses unless the multiset equals both the expected
directions and the filed list's own. `47`'s measured fact is why it must exist rather than be
assumed: vispath does not preserve endpoint order and may flip a pair, so a reversal the renderer
quietly undid would have shipped a figure whose arrows contradict its CSV.

**The first version of that gate was wrong and refused a correct figure.** It compared the painted
counter against its own reversal, which fires on *any* directed graph — `a → b` reversed is
`b → a`, which a one-directional figure never contains — so it rejected the run while printing
exactly the 15/22/22 split that was wanted. The real signal for "the renderer flipped some pairs"
is a class drawn in **both** directions, and that is what it now tests. Because a guard that never
fails is not a gate either, the fixed predicate was exercised against three wrong hypotheses in a
probe: five pairs swapped inside an otherwise-correct payload → refused as both-ways; the whole
reversal lost (the pre-reversal directions) → refused on count; one edge missing → refused on count.
The correct figure passes. This is §7's *a checker that disagrees with a correct artifact is worse
than none*, caught by reading the refusal's own output rather than by fixing the artifact.

The refused run left two things behind that had to be dealt with before the clean re-run: its
working render (the S3 guard refused the next render into the same stamp directory, so it was
deleted) and its CSV — which the re-run then reported `unchanged — the derivation is deterministic`,
the accidental but welcome proof that the bytes are a function of the tables and not of the run.

## Retirement, and what a layout backup cannot carry

The previous generation moved as ONE group — list, view and backup together — into
`archive/2026-10-09_superseded/020952/data/clock_validated_expanded/`, each byte re-hashed against
`git show HEAD:` (`7729f64dad6d`, `4e959f61978d`, `bf24aefcd3ff`, all equal), so `46`'s 2026-10-08
record still reaches the bytes it cites. §3 forbids editing a filed export in place, which is why
the CSV moved with the view rather than being overwritten.

`44` then re-exported the whole seven-view set. The six other backups changed digest in
`timestamp`/`state.timestamp` only, verified per file against `HEAD`. Worth stating what that
backup does **not** carry: `exportLayout()` writes no edge endpoints — its edge-bearing members are
`edgeStyles`/`edgeGeometry`/`edgeRoute` and friends, keyed positionally as `edge_0…N`, and
`edgeGeometry` is empty for this figure. So a layout backup cannot lose the reversal, and the
restore gate's `edge_styles` check (one style, `rgb(100,116,139)` @ 0.6) stays direction-agnostic
by design. A figure that varied per-edge styles would be a different story, and `47`/`49` are
already keyed by endpoints for that reason.

## Looked at the output

Rendered through headless Chrome and read: the eight `(mapped)` FAFB nodes on the far left now have
arrows **arriving** in them from BANC's green native names, the neuron bands fan left to their name
and right to their outcome, and the legend still reads `BANC (37) · FAFB (13) · FRAGMENTS (1) ·
NON_CLOCK (5) — 56 nodes, 59 connections`. Nothing moved positionally; the only visible difference
is which end of each line carries the head, which is the whole request.

## Reading caveat published with the figure

Two of the three arrow classes now point left and one points right, so a reader who follows the page
left-to-right must not take the left-hand FAFB column as a source. That sentence is in the
manifest's caveats (first position) and in the script's caveat list for future runs — the copy filed
by THIS pass carries it, and the first pass's manifest is preserved beside it as
`run_manifest-20261009_021500-reversed-arrows.json`, because a date-keyed record folder holds ONE
`run_manifest.json` and a second run replaces it (§7).

## Second pass, same folder: the header route as data, and `fragments` renamed to `DN3 fragments`

**Question.** "Add one header route for the edge list, and visualized:
`mapped FAFB type <- BANC type <- BANC bodyId -> validated FAFB type`", answered when I asked where a
header can live to: **"write as 4 edges in the csv and visualized in the network. I will layout if
later"** — so the route had to become rows and nodes, not a `#` comment line (which `pd.read_csv`
would have to be told to skip, and `41.read_rows` gates the first three columns for exactly that
reason) and not the page title (which vispath only paints in the browser tab). And: **"Your wording
as written"**, on whether the last hop should be renamed because only 6 of the 22 outcomes are a FAFB
letter. Then, separately: **rename `fragments` to `DN3 fragments`**.

**The count is the sentence's, and it is stated rather than quietly met.** The route contains four
names and **three** arrows, so the header is 4 nodes / 3 edges / 3 CSV rows — writing a literal
fourth edge would have meant inventing a hop the route does not state, in a figure whose whole
discipline is that an edge is a claim. The measurement is published in the manifest's
`header_route.count_measured` with that reason, and the figure grew from 59 edges / 56 nodes to
**62 edges / 60 nodes**.

**Script.**

```
python analysis/46_banc_unmatched22_network.py          # live generation 20261009_111337
python analysis/44_export_network_backups.py            # the whole family set, seven views
```

## What the header is, mechanically

* **The list opens with it**, in the order written: `BANC type → mapped FAFB type`,
  `BANC bodyId → BANC type`, `BANC bodyId → validated FAFB type`. Gate 12 refuses if those three
  rows are not the first three, in that order.
* **Its four ids are the user's words verbatim**, and each gets its own *kind*
  (`header_mapped` / `header_native` / `header_neuron` / `header_validated`) so the direction census
  reads as the route reads, while all four share one **group**, `HEADER`.
* **Its ink is imported, not chosen**: the style file's own `edgeStyles` base —
  `rgb(100,116,139)` → `#64748b` — which is the one colour in that file no *node* group uses, so the
  legend cannot be read as a fifth dataset. Gate 12 refuses if it ever coincides with a data hue. The
  browser now measures five fills where it measured four.
* **Every hover carries the count it stands for** — `stands for:15 native -> mapped-FAFB pair edges
  (15's claimed pairs)` / `22 neuron -> native-name edges` / `22 neuron -> outcome edges (6 a §0
  letter, 6 a named non-clock cell, 10 DN3 fragments)` — and gate 12's second half re-measures those
  numbers against the **rendered** payload, refusing a hop whose class is empty. A legend may not
  point at ink the figure does not paint.
* **No header node touches a data row** (gate 12 refuses a role name appearing as either endpoint of
  a neuron's edge), and gate 8 now measures the four role labels disjoint against the native, outcome,
  mapped **and bodyId** sets — all four intersections empty, measured.
* **Its pitch is solved from its own labels.** The four measure 68.5 / 39.6 / 48.5 / 71.6 px at the
  state's 8 px font — a 32 px spread among themselves — so the row's pitch is the widest adjacent
  *pair* plus the usual 14 px of air (74.05 px), which is `49`'s lesson: a pitch sized to the single
  widest label on a uniform grid is the wrong question when the nodes are not on a grid. The row sits
  `HEADER_DY` 130 px above the topmost node, centred on the **columns'** x span rather than on the
  model origin, because the four columns are not symmetric about x = 0. That is a placement, not a
  design: the user is re-laying it out by hand.

## The direction gate got stricter, because a legend needs it

The kind-pair census can see a *class* drawn the wrong way, but a header arrow swapped with its own
reverse would still have counted as one header edge and stayed invisible. So gate 10 now also
compares the payload's `(source, target)` **multiset against the filed list's, endpoint for
endpoint**. It was not written as a hope: the equality was measured over all 59 data edges of the
`-20261009_021500` view first (probe: exactly equal), which is what makes it a usable gate rather
than an assumption about what vispath does to endpoint order. It passed on the new 62-edge figure
too, and the run prints the eight direction classes it now proves.

## `DN3 fragments` is a claim, so its witness is the volume

The rename says something about ten neurons, so it is gated on BANC's **own** index rather than on
`16`'s copy of it: `read_rows` now reads `Sub Class` alongside `type`, compares it for **all 22**
rows in both directions (a one-sided check could not see a roster whose column had drifted empty),
and refuses any fragment row that is not `DN3`. Measured: all ten are — `CB1791` ×3, `CB2438`,
`CB3508`, `CB3764` ×2, `CB3765`, `CB2901`, `CB2989`, seven of them also `Class == circadian_neuron`
and three naming only an accession. Each of the ten outcome edges now carries
`basis: trace is fragments, not a cell; BANC's own Sub Class:DN3` in its hover.

**The disposition did not move.** `unmatched_fragments` remains the token, `22.GROUP_HUE`'s key and
`16`'s census word — renaming a token would put this figure out of vocabulary with the tables that
publish it, which is the inverse of the §9 trap this family keeps hitting.

## Deliverables, retirement, grade

| file | digest |
| --- | --- |
| `BANC_unmatched22_validated_edgelist.csv` | 16,703 B, `18d707609727`, 62 edges / 60 nodes (was `3c36218bf5c2`) |
| `BANC_validated_unmatched22_network-20261009_111337.html` | 2,045,857 B, `62e543374155`, offline |
| its `44` backup | 45,817 B, `c3c0c01a6351`, 60 nodes back ≤0.5 px |

The reversed-arrows generation moved as one group — list, view and backup — into
`archive/2026-10-09_superseded/111023/data/clock_validated_expanded/`, each re-hashed against
`git show HEAD:` (`3c36218bf5c2`, `22c13acb3285`, `5a60755a6184`, all equal) and staged as three
`R100` renames, so this folder's own first-pass citation still reaches its bytes.

An intermediate generation (`-20261009_111037`, CSV `aeb39d9971dd`) was **deleted, not archived**: it
was never committed and never cited, and the only difference is one hover string that said
`10 fragments` where the node is now `DN3 fragments`. §3's no-edit rule binds the filed export, and
retiring an uncommitted, uncited cut by re-rendering is the same call `48` recorded for its four
pre-generations.

**Grade: DROCAT `2fa5f7d` with `drocat_dirty: false`** for both the render and the backup pass, so
this is a quotable figure — the sibling's `src/comparison/` edits that made the first pass's tree
dirty are committed now.

**Style source, re-measured because it is still dirty by a sibling session**
(`figures/type_mapper-mapping_graph-20261003_230026-layout-bak.json`, working `1eacbe776ad4` against
HEAD `0ad6a2c9b7f9`, deliberately left unstaged): the whole difference is the document `timestamp`,
`state.timestamp`, `state.zoom` (1.3495 → 1.4661), `state.pan`, `globalStyles.spacingY`
(4.2857 → 7.7143) and **25** `nodeGeometry` entries that gained a hand-set border where HEAD has 0 —
110 changed leaves of 2,221. None of it is on the path this figure reads: the eight `globalStyles`
keys `41.read_style_state` asks for, `groupDefaults`, `edgeStyles`, the node (w, h) multiset and all
103 positions are **equal to HEAD**, so the imported style is committed bytes even though the file's
digest is not. `48` measured the same drift on an earlier cut of this file and counted 26 bordered
nodes, so the sibling is still editing it; the count above is this run's measurement, not theirs.

## Looked at the output

Rendered through headless Chrome and read at 1700 × 1200, then cropped:

* the header row draws across the top as
  `mapped FAFB type — BANC type ← BANC bodyId — validated FAFB type` in slate, and the arrowhead into
  `BANC type` is visible. The other two heads land **under** their target's own label, because vispath
  paints a node's label centred over the box (45 × 20 px) and these labels are 68–72 px wide — so
  spacing the row further cannot uncover a head, and this is the same property that puts the 18-digit
  bodyIds over their own edges throughout the figure. The directions are proven in the payload and in
  the CSV; the row reads best once it is laid out by hand, which the user has said they will do.
* the legend now reads `BANC (37) · FAFB (13) · FRAGMENTS (1) · HEADER (4) · NON_CLOCK (5) —
  60 nodes, 62 connections`, and the header's swatch is the slate of the lines, not a dataset hue.
* the far-right outcome node reads `DN3 fragments` in the fragments red with ten arrows arriving, and
  the browser measures 60 nodes at the authored positions ≤0.5 px, zoom 0.91, rendered box
  106…1213 × 61…761 inside 1320 × 822, one edge colour, five fills.

## What the header does not license

The route's last hop is the user's wording, `validated FAFB type`, while the file's own
`target_group` column says the truth: 6 of the 22 outcomes are a FAFB clock letter, 6 are a named
non-clock cell and 10 are DN3 fragments. So the header names the **role** and the ink plus the hover
carry the split — the page may not be read as "22 neurons were each validated onto a FAFB type", and
the manifest's `header_route.wording_kept` and the caveats say so in those terms.

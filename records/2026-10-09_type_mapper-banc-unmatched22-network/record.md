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
manifest's caveats (first position) and in the script's caveat list for future runs — note that the
manifest filed by this run predates that added line, since editing a filed manifest to add prose
would make it no longer what the run wrote.

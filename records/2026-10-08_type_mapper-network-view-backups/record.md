# 2026-10-08 — `44`: a fifth view, and the first real run of the layout-only default

**Question.** `46` filed a fifth live network view
(`BANC_validated_unmatched22_network-20261008_200855.html`). The user's rule of 2026-10-07 is that
every live view has ONE layout backup, so the new view joins `44`'s `FAMILIES` rather than
backing itself up — a backup path in two places is how one view ends up with two.

**Script.** `python analysis/44_export_network_backups.py` (no `--with-graph`), then the same
command with `--view unmatched22` first to see the new family alone. DROCAT `55d6a62`,
**`drocat_dirty: true`** → these are regenerable backups of a working figure; the four
`20261007_173315` views they describe stay quotable on their own render tree.

## The part that matters: the opt-in default had never run

Yesterday's retention change made `exportGraph()` opt-in and left the layout as the default. It was
verified by `--dry-run` only — and `--dry-run` returns before the browser harness and before the
manifest write, so **three defects in that path were invisible until this run executed it**:

1. the capture harness still called `exportLayout()` **and** `exportGraph()` while the gate expected
   one blob → `expected 1 export(s), got n=2` on every view;
2. graph gate 3 ran unconditionally, so with `graph = None` it compared an empty node set against
   the view → `graph export node set differs (0 vs 48)`;
3. the manifest field `live_views` was a Python `set` → `TypeError: Object of type set is not JSON
   serializable`, after both gates had been passed and the files written.

All three are fixed here: the harness now calls exactly the handlers the flags ask for (the graph
call is substituted out when `--with-graph` is off), gate 3 is inside that same condition, and
`live_views` is sorted. The lesson is recorded in `AGENTS.md` §7: **a `--dry-run` proves the plan,
not the run** — a flag that changes what a browser harness does cannot be verified by the path that
never opens the browser.

## What was exported, and what proves it

Five backups, each written verbatim from the bytes the page's own `exportLayout()` produced and
re-hashed, each restore-gated against the live view with its baked `__SAVED_LAYOUT__`/fit scripts
stripped — so only the exported state can put the arrangement back:

| view | nodes / edges | layout bytes | sha256 | restore gate |
| --- | --- | --- | --- | --- |
| `MCNS_validated_SMP227_network-20261007_173315` | 9 / 12 | 9,216 | `21811ce073fe…` | 9 nodes ≤0.5 px, colours equal |
| `MCNS_validated_CB4091_SMP217_network-20261007_173315` | 31 / 52 | 27,421 | `fe53b8aaf349…` | 31 nodes ≤0.5 px |
| `BANC_validated_unmatched22_network-20261008_200855` | 48 / 44 | 35,872 | `215b1159f9e6…` | 48 nodes ≤0.5 px, `round-rectangle` 45×20 |
| `type_mapper-flow_network-pptsafe-20261007_173315` | 14 / 44 | 21,528 | `16326c7a9a2c…` | 14 nodes ≤0.5 px, mixed `ellipse` 120×40 + round-square 100×40 |
| `type_mapper-mapping_graph-20261007_173315` | 103 / 85 | 84,305 | `64c5fd0fe467…` | 103 nodes ≤0.5 px, hand-set widths 50/55/75 |

Each layout is `version 2.0` / `type network-state`, its `state.positions` ids set-equal to the
view's nodes, `metadata.nodeCount` equal, and its legacy `layout` map agreeing with
`state.positions` to 1e-9 for every node.

**The four older backups moved bytes, and only this:** re-exporting them on 2026-10-08 changed
`timestamp` at the top level and `state.timestamp` inside — measured per file by diffing the parsed
JSON against the copy kept from before the run. Positions, colours, geometry, groups and the
`globalStyles` are identical, so the arrangement each backup describes is unchanged; the views
themselves were not touched (their digests are the ones `2026-10-07_…-network-view-backups/`
records).

## Same day, second pass: a sixth view, and the set re-exported whole

`47` filed `MCNS_validated_5thsLNv_LNd6_network-20261008_205900.html` (the `5thsLNv_LNd6` double
claim), so its family joined `FAMILIES` and the backup set is now **six**. The first export of this
round ran with `--view 5thsLNv` alone, which wrote a one-view manifest into today's record folder
and overwrote the five-view one — the record topic is keyed by date, not by run — so the whole set
was re-exported afterwards and the manifest below describes all six live views.

| view | nodes / edges | layout bytes | sha256 | restore gate |
| --- | --- | --- | --- | --- |
| `MCNS_validated_SMP227_network-20261007_173315` | 9 / 12 | 9,216 | `2c4d3b31f78e…` | 9 nodes ≤0.5 px |
| `MCNS_validated_CB4091_SMP217_network-20261007_173315` | 31 / 52 | 27,421 | `a2d7fc7faf51…` | 31 nodes ≤0.5 px |
| `BANC_validated_unmatched22_network-20261008_200855` | 48 / 44 | 35,872 | `0dddcf22fd8f…` | 48 nodes ≤0.5 px |
| `MCNS_validated_5thsLNv_LNd6_network-20261008_205900` | 7 / 12 | 8,337 | `5faf73617d79…` | 7 nodes ≤0.5 px |
| `type_mapper-flow_network-pptsafe-20261007_173315` | 14 / 44 | 21,528 | `52a12f153a54…` | 14 nodes ≤0.5 px, mixed `ellipse` 120×40 |
| `type_mapper-mapping_graph-20261007_173315` | 103 / 85 | 84,305 | `682c7f98bf3c…` | 103 nodes ≤0.5 px, widths 50/55/75 |

The `47` backup is the one that matters as evidence of the edge classes: the exported state carries
its `edgeStyles` — 4 edges at the style file's 0.6 and 4 at 0.22 — and the restore gate put all
seven nodes back within 0.5 px with the same colours and sizes, so the faint edges are part of what
the backup preserves, not a browser-side accident.

The five digests that changed since the first pass changed **only in their `timestamp` and
`state.timestamp`** fields, as measured before; the views themselves were not touched.

## Same day, third pass: `46`'s family is re-drawn with a fourth column

`46` gained the upstream mapped-FAFB layer (`records/2026-10-08_type_mapper-banc-unmatched22-network/`),
so its live view moved from `…-20261008_200855.html` (48 nodes) to `…-20261008_214500.html`
(56 nodes / 59 edges) and the family's backup had to follow it.

| view | nodes / edges | layout bytes | sha256 | restore gate |
| --- | --- | --- | --- | --- |
| `MCNS_validated_SMP227_network-20261007_173315` | 9 / 12 | 9,216 | `99ad560e45af…` | 9 nodes ≤0.5 px |
| `MCNS_validated_CB4091_SMP217_network-20261007_173315` | 31 / 52 | 27,421 | `04c5a5f97ee5…` | 31 nodes ≤0.5 px |
| **`BANC_validated_unmatched22_network-20261008_214500`** | **56 / 59** | **43,049** | `3a899931fd74…` | **56 nodes ≤0.5 px, four hues** |
| `MCNS_validated_5thsLNv_LNd6_network-20261008_205900` | 7 / 12 | 8,337 | `bcc25c0b5fef…` | 7 nodes ≤0.5 px |
| `type_mapper-flow_network-pptsafe-20261007_173315` | 14 / 44 | 21,528 | `e797eb51a920…` | 14 nodes ≤0.5 px, mixed `ellipse` 120×40 |
| `type_mapper-mapping_graph-20261007_173315` | 103 / 85 | 84,305 | `c955d9af1d3c…` | 103 nodes ≤0.5 px, widths 50/55/75 |

The set is still **six views and six backups**, because `41.archive_prior_generations()` now retires
a generation's `-layout-bak.json` **with** its view: `46`'s `200855` backup moved to
`archive/2026-10-08_superseded/214353/data/clock_validated_expanded/` beside the view it describes.
Without that, one family would have held a live view, a stale backup of the previous arrangement, and
a fresh backup — the "two backup paths" defect, arriving through retention instead of through a
second producer. The move is one `archive_superseded_all()` call per generation, so a view and its
sidecar land in ONE `<HHMMSS>` folder rather than two a second apart.

The other five backups changed digest again for the same measured reason as the second pass:
`timestamp` and `state.timestamp` only. DROCAT `36ad234` dirty; the `20261007_173315` views these
describe stay quotable, and `46`'s new generation is a working figure.

## Same day, fourth pass: a seventh view, and the backup that has to preserve INK

`48` filed `MCNS_validated_type_level_network-20261008_235900.html` (the type-level mapping with the
neuron count as the weight), so the family set is **seven**. This view is the first whose backup has
to put back more than the arrangement: its claim is the **edge width**, authored as a per-edge
cytoscape style bypass in the state's `edgeGeometry`, so a restore that reproduced the positions and
lost the widths would hand back a figure whose ink contradicts its data.

| view | nodes / edges | layout bytes | sha256 | restore gate |
| --- | --- | --- | --- | --- |
| `MCNS_validated_SMP227_network-20261007_173315` | 9 / 12 | 9,216 | `99ad560e45af…` | 9 nodes ≤0.5 px |
| `MCNS_validated_CB4091_SMP217_network-20261007_173315` | 31 / 52 | 27,421 | `04c5a5f97ee5…` | 31 nodes ≤0.5 px |
| `BANC_validated_unmatched22_network-20261008_214500` | 56 / 59 | 43,049 | `3a899931fd74…` | 56 nodes ≤0.5 px |
| `MCNS_validated_5thsLNv_LNd6_network-20261008_205900` | 7 / 12 | 8,337 | `bcc25c0b5fef…` | 7 nodes ≤0.5 px |
| **`MCNS_validated_type_level_network-20261008_235900`** | **10 / 7** | **9,281** | `26ef1686e8a0…` | **10 nodes ≤0.5 px + all 7 authored edge widths ≤0.05 px** |
| `type_mapper-flow_network-pptsafe-20261007_173315` | 14 / 44 | 21,528 | `e797eb51a920…` | 14 nodes ≤0.5 px, mixed `ellipse` 120×40 |
| `type_mapper-mapping_graph-20261007_173315` | 103 / 85 | 84,305 | `c955d9af1d3c…` | 103 nodes ≤0.5 px, widths 50/55/75 |

The restore probe therefore grew two fields — `source`/`target` and `width` per edge — and the gate
reads the authored widths out of the exported state's own `edgeGeometry` and compares them to what
comes back. It fires only for a view that authors widths, so the six older families are gated exactly
as before. `48`'s seven edges came back at 5.0 / 2.143 / 2.143 / 1.071 / 1.071 / 0.714 / 0.714 px,
each within 0.05 px of what the figure wrote.

This is also the first pass where the run itself landed on a **clean** DROCAT (`acaf300`,
`drocat_dirty: false`) while the view it describes was rendered on a dirty one (`86032f3`): the
backups are quotable bytes, `48`'s pixels stay a working figure, and §5's rule is why the two grades
are stated separately rather than inherited from whichever run came last.



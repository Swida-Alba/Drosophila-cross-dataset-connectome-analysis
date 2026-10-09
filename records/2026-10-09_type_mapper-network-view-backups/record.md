# 2026-10-09 — `44`: eight views, and the family table follows a split

**Question.** `48` was split into two type-level figures at the user's request, so the family table
lost `MCNS_validated_type_level_network` and gained
`MCNS_validated_5thsLNv_LNd6_SMP227_type_level_network` and
`MCNS_expansion_CB4091_SMP217_type_level_network`. `44` owns the family list — a view is never backed
up by its own producer — so the list edit is part of the split, not a follow-up to it.

**Script.** `python analysis/44_export_network_backups.py` (no `--with-graph`), after a `--dry-run`
that printed all eight resolutions. DROCAT `287c630`, **`drocat_dirty: false`** → quotable bytes,
and for once the views they describe are quotable too: both new generations rendered on the same
clean tree.

**Run through the whole set, never one view.** The topic folder is date-keyed, so a
`--view`-scoped run writes a manifest that silently un-documents the other seven (§7's
"a date-keyed record folder holds ONE manifest", met twice on 2026-10-08). The `--dry-run` above is
also the check that the retired base really has no live view left: `newest_view()` would have
reported `family … has no live view` for a base whose generation was archived but whose name stayed
in the table, and it did not fire, because the entry was removed in the same edit.

## What was exported, and what proves it

Eight backups, each written verbatim from the bytes the page's own `exportLayout()` produced,
re-hashed, and restore-gated against the live view with its baked `__SAVED_LAYOUT__`/fit scripts
stripped — so only the exported state can put the arrangement back:

| view | nodes / edges | layout bytes | sha256 | restore gate |
| --- | --- | --- | --- | --- |
| `MCNS_validated_SMP227_network-20261007_173315` | 9 / 12 | 9,216 | `4a6cbd2b5614…` | 9 nodes ≤0.5 px, colours equal |
| `MCNS_validated_CB4091_SMP217_network-20261007_173315` | 31 / 52 | 27,421 | `25072c24b3ed…` | 31 nodes ≤0.5 px |
| `BANC_validated_unmatched22_network-20261008_214500` | 56 / 59 | 43,049 | `773689c38c5c…` | 56 nodes ≤0.5 px |
| `MCNS_validated_5thsLNv_LNd6_network-20261008_205900` | 7 / 12 | 8,337 | `25b95d0b1e69…` | 7 nodes ≤0.5 px |
| **`MCNS_validated_5thsLNv_LNd6_SMP227_type_level_network-20261009_001500`** | **6 / 4** | **6,613** | `6e2231c02f08…` | **6 nodes ≤0.5 px + all 4 authored widths ≤0.05 px (0.7 / 0.7 / 1.05 / 1.05)** |
| **`MCNS_expansion_CB4091_SMP217_type_level_network-20261009_001500`** | **5 / 3** | **5,794** | `3e4c9f472293…` | **5 nodes ≤0.5 px + all 3 authored widths ≤0.05 px (4.9 / 2.1 / 2.1)** |
| `type_mapper-flow_network-pptsafe-20261007_173315` | 14 / 44 | 21,528 | `7ff6e092140b…` | 14 nodes ≤0.5 px, mixed `ellipse` 120×40 |
| `type_mapper-mapping_graph-20261007_173315` | 103 / 85 | 84,305 | `371cb7d7cd56…` | 103 nodes ≤0.5 px, hand-set widths 50/55/75 |

The two bold rows are the first case where **two** live views must preserve a claim in their backup
rather than only an arrangement. The width gate is data-driven — it reads `state.edgeGeometry` and
fires per view that authored widths — so the six older families are gated exactly as before and
neither new view can pass on positions alone.

## What changed, measured

The six older backups changed digest against `HEAD` for the only reason a re-export has: `timestamp`
and `state.timestamp`. That was checked per file, by parsing `git show HEAD:<path>` beside the new
bytes and comparing the two with those two keys removed — all six equal. So the record of a
re-export is a statement about which fields moved, not a claim that nothing moved.

The retired single generation is not in this table: `MCNS_validated_type_level_network-20261008_235900`
and its backup moved to `archive/2026-10-09_superseded/010240/data/clock_validated_expanded/` before
the run (one `git mv` group, each byte re-hashed against `git show HEAD:` — see
`records/2026-10-09_type_mapper-mcns-type-level-networks/`), so no live folder holds an arrangement
nothing live draws.

## Second pass, same folder: `49`'s merge took two families out and put one in

`49` merged `41`'s SMP227 view and `47`'s double-claim view into one figure, and the user chose to
retire both sources, so `FAMILIES` lost `MCNS_validated_SMP227_network` and
`MCNS_validated_5thsLNv_LNd6_network` and gained `MCNS_validated_SMP227_5thsLNv_LNd6_network`:
**eight views became seven.** The two retired bases were removed in the same edit rather than left
beside their successors — a family whose live generation has been archived makes `newest_view()`
raise `family … has no live view`, and the `--dry-run` over all seven is the check that the table and
the folder agree.

| view | nodes / edges | layout bytes | sha256 | restore gate |
| --- | --- | --- | --- | --- |
| **`MCNS_validated_SMP227_5thsLNv_LNd6_network-20261009_015500`** | **16 / 24** | **14,913** | `acf159eaeb8d…` | **16 nodes ≤0.5 px, colours equal, and BOTH edge styles back (`0.6` and `0.22`)** |
| `MCNS_validated_CB4091_SMP217_network-20261007_173315` | 31 / 52 | 27,421 | `b38f058306aa…` | 31 nodes ≤0.5 px |
| `BANC_validated_unmatched22_network-20261008_214500` | 56 / 59 | 43,049 | `bf24aefcd3ff…` | 56 nodes ≤0.5 px |
| `MCNS_validated_5thsLNv_LNd6_SMP227_type_level_network-20261009_001500` | 6 / 4 | 6,613 | `805467e87bdc…` | 6 nodes ≤0.5 px + 4 authored widths ≤0.05 px |
| `MCNS_expansion_CB4091_SMP217_type_level_network-20261009_001500` | 5 / 3 | 5,794 | `a7b6a7eeab5f…` | 5 nodes ≤0.5 px + 3 authored widths ≤0.05 px |
| `type_mapper-flow_network-pptsafe-20261007_173315` | 14 / 44 | 21,528 | `9f394baa0d9f…` | 14 nodes ≤0.5 px, mixed `ellipse` 120×40 |
| `type_mapper-mapping_graph-20261007_173315` | 103 / 85 | 84,305 | `1ad67f41b883…` | 103 nodes ≤0.5 px, hand-set widths 50/55/75 |

The merged view carries no `edgeGeometry` widths — every weight is 1, so `49` authors none and the
width gate correctly stays silent for it. What its backup must preserve instead is the **two edge
classes**, and the restore gate's `edge_styles` shows both coming back: a restore that flattened them
would return a figure in which the double claim reads as a single claim, which is the §9 error `47`
was built to prevent. The digests in the first-pass table above are therefore superseded for the
three families this pass re-exported; the eight-view manifest is preserved beside this one as
`backup_manifest-20261009_001500-eight-views.json`, because the topic folder is date-keyed and a
second run replaces `backup_manifest.json` rather than adding to it (§7).

The six older backups again changed digest in `timestamp`/`state.timestamp` only — re-checked per
file against `git show HEAD:` with those two keys stripped, all six equal. DROCAT `287c630` with
**`drocat_dirty: true`** this time (a sibling session has three `src/comparison/` files uncommitted):
the backups are regenerable bytes, and the grade that matters is the one on the render, which
`records/2026-10-09_type_mapper-smp227-5thslnv-merged-network/` states for the merged view itself.

## Third pass, same folder: `46`'s reversed arrows, and what a layout backup cannot carry

`46` re-filed its view with the two left-hand hops pointing away from the neuron, so the set is still
**seven views and seven backups** — the BANC entry is new (43,049 B, `1a5b75a06711…`, 56 nodes back
≤0.5 px with the same colours and `round-rectangle` 45×20) and the other six moved only in
`timestamp`/`state.timestamp`, re-verified per file against `git show HEAD:` with those two keys
removed. The merge pass's seven-view manifest is preserved beside this one as
`backup_manifest-20261009_015500-seven-views.json`, so the folder documents all three passes rather
than only the last (the date-keyed rule again).

Worth stating what this backup does **not** carry, because the round is about edge direction:
`exportLayout()` writes no edge endpoints. Its edge-bearing state members are
`edgeStyles`/`edgeGeometry`/`edgeRoute`/`edgeAnchor`/`edgeVisibility`/`edgeWeightLabels`/
`edgeWidth`/`edgeWidthScale`, the first two keyed **positionally** as `edge_0…N`, and `edgeGeometry`
is empty for this figure. So a layout backup cannot lose a reversal — the arrows live in the view's
own baked payload, where gate 10 counts them. A figure that varied per-edge styles is the exception
where positional keying would matter, which is why `47`/`49` key by endpoints; `46` gives every edge
the same style, so its restore gate reports one `(rgb(100,116,139), 0.6)` class and that is the
whole of what it can honestly assert about ink. DROCAT `287c630` **dirty** at this pass.

## Fourth pass, same folder: `49` renamed and reduced, and the order of operations refused

`49`'s merged view was renamed to `MCNS_validated_5thsLNv_LNd6_SMP227_network-20261009_023500.html`
(the type order reversed to fit `48`'s type-level sibling) and re-rendered with the faint class gone,
so `FAMILIES` lost the SMP227-first base and gained the 5thsLNv-first one. **The order of operations
mattered and produced a correct refusal**: renaming the base before the old view had moved made
`newest_view()` raise `family 'MCNS_validated_5thsLNv_LNd6_SMP227_network' has no live view` — the
check doing its job rather than a defect, and the reason the `--dry-run` over the whole set is the
standing verification that table and folder agree. After the old generation retired (list + view +
backup as one group to `archive/2026-10-09_superseded/023225/`, three bytes re-hashed against
`git show HEAD:` and equal), the set resolved at seven again.

| view | nodes / edges | layout bytes | sha256 | restore gate |
| --- | --- | --- | --- | --- |
| **`MCNS_validated_5thsLNv_LNd6_SMP227_network-20261009_023500`** | **16 / 20** | **14,110** | `77029230998a…` | **16 nodes ≤0.5 px, colours equal, ONE edge style back (`rgb(100,116,139)` @ 0.6) — the faint class is gone, so there is only one to preserve** |
| `MCNS_validated_CB4091_SMP217_network-20261007_173315` | 31 / 52 | 27,421 | `c4b5b9e5650e…` | 31 nodes ≤0.5 px |
| `BANC_validated_unmatched22_network-20261009_021500` | 56 / 59 | 43,049 | `5a60755a6184…` | 56 nodes ≤0.5 px |
| `MCNS_validated_5thsLNv_LNd6_SMP227_type_level_network-20261009_001500` | 6 / 4 | 6,613 | `7a58f651d0f3…` | 6 nodes ≤0.5 px + 4 authored widths ≤0.05 px |
| `MCNS_expansion_CB4091_SMP217_type_level_network-20261009_001500` | 5 / 3 | 5,794 | `494d33c510b9…` | 5 nodes ≤0.5 px + 3 authored widths ≤0.05 px |
| `type_mapper-flow_network-pptsafe-20261007_173315` | 14 / 44 | 21,528 | `3b0ae8bbd311…` | 14 nodes ≤0.5 px, mixed `ellipse` 120×40 |
| `type_mapper-mapping_graph-20261007_173315` | 103 / 85 | 84,305 | `77a66b41ae1a…` | 103 nodes ≤0.5 px, widths 50/55/75 |

The second-pass table's claim that this family's backup must preserve **two** edge classes is now
superseded for the merged view: with the settlement-only re-render there is one class, and the
restore gate reports exactly that. The six unchanged families again moved only in
`timestamp`/`state.timestamp`, verified per file with those keys stripped, and the third pass's
manifest is preserved beside this one as `backup_manifest-20261009_021500-seven-views.json`, so the
folder documents all four passes. DROCAT `2fa5f7d` with **`drocat_dirty: false`** — the sibling's
`src/comparison/` edits landed between the third and fourth passes, so this pass's backups and `49`'s
pixels share one clean tree, while `46`'s reversed view was rendered on the dirty `287c630` and keeps
that grade in its own record (§5 states both rather than letting the newest run speak for the set).

## Fifth pass, same folder: `46`'s header route grew its view by four nodes

`46` added a header route to its list and its figure, so the family is still **seven views and seven
backups** and `FAMILIES` did not move at all: a header row adds nodes to one family, it does not
create one. What did move is that family's shape — 56 nodes / 59 edges became **60 / 62**, and its
backup from 43,049 B to 45,817 B — so the restore gate is now a different claim than the third and
fourth passes made about the same file: it puts **60** nodes back within 0.5 px with the same colours,
shapes (`round-rectangle`) and sizes (45 × 20), and the extra four are the route's role nodes, which
carry the state file's line ink `rgb(100,116,139)` as a fifth painted fill.

| view | nodes / edges | layout bytes | sha256 |
| --- | --- | --- | --- |
| **`BANC_validated_unmatched22_network-20261009_111337`** | **60 / 62** | **45,817** | `c3c0c01a6351…` |
| `MCNS_validated_5thsLNv_LNd6_SMP227_network-20261009_023500` | 16 / 20 | 14,110 | `754a1f5f48e6…` |
| `MCNS_validated_CB4091_SMP217_network-20261007_173315` | 31 / 52 | 27,421 | `243da827d56e…` |
| `MCNS_validated_5thsLNv_LNd6_SMP227_type_level_network-20261009_001500` | 6 / 4 | 6,613 | `f4e9c0c47a40…` |
| `MCNS_expansion_CB4091_SMP217_type_level_network-20261009_001500` | 5 / 3 | 5,794 | `974607ef48a8…` |
| `type_mapper-flow_network-pptsafe-20261007_173315` | 14 / 44 | 21,528 | `458ba4cdcb8b…` |
| `type_mapper-mapping_graph-20261007_173315` | 103 / 85 | 84,305 | `87e3e6922a3b…` |

The six unchanged families again moved only in `timestamp`/`state.timestamp`, verified per file with
those two keys stripped against `git show HEAD:` — and one file this pass's probe surfaced is worth
naming so nobody re-asks: `figures/type_mapper-flow_network-20260928_113705-layout-bak.json` is
byte-identical to HEAD and is NOT in the family, because `43` superseded that generation with the
`-pptsafe-` one. It is a beside-view layout file `09` filed, not a live backup, and `44` correctly
never touched it.

The fourth pass's manifest is preserved beside this one as
`backup_manifest-20261009_023500-seven-views.json`, so the folder now documents all five passes (the
date-keyed rule again). DROCAT `2fa5f7d` with **`drocat_dirty: false`** for this pass, the same clean
tree `46`'s re-render was graded on, so the view and its backup are quotable bytes on one commit.

## Sixth pass, same folder: `51`'s SMP540 view joined the family

One view exported this time, because one view is new: `51` filed
`data/clock_validated_expanded/BANC_validated_SMP540_network-20261009_203313.html` (3 nodes / 2 edges)
and `44.FAMILIES` gained its entry beside `46`'s BANC view. The rule is unchanged and this is the
case that tests whether it is a rule or a habit — **a three-node figure gets a backup like a
sixty-node one**, because "every live view has exactly one layout backup" is what makes
`newest_view()` decidable, and a small figure is where an exception would be written in.

The restore gate did its job at that size: the exported state alone put all **3** nodes back within
0.5 px with the same fills, the `round-rectangle` shape and the 45×20 geometry. No `edgeGeometry`
exists on this view (every weight is 1), so the width re-measurement `48`'s pair needs is correctly
absent rather than vacuously passing.

`--view SMP540` scoped the run, so the other seven backups were not touched and their bytes stayed as
the fifth pass wrote them. The manifest this run wrote describes one view, and the five-view folder
now holds the previous live manifest preserved as
`backup_manifest-20261009_111337-seven-views.json` — re-hashed byte-identical against
`git show HEAD:` (`bc4340e71b25`), which is the date-keyed rule §7 records, applied the fifth time in
one day.

DROCAT `2fa5f7d` with **`drocat_dirty: true`** this pass: a sibling session has the toolkit's
`src/coana.py`, `ui/config.py` and three `ui/tabs/` files modified plus new `src/route_plan.py` work
untracked. None of that is on `44`'s path (it drives Chrome over the filed HTML and never imports the
toolkit's UI), but §5 grades the tree rather than the file list, so this pass's bytes are a working
figure until DROCAT commits and the run is repeated.

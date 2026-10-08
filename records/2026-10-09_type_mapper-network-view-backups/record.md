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

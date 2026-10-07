# 2026-10-07 — a layout and a graph backup for each live network view (`type_mapper-network-view-backups`)

**Asked for:** "export a layout and a graph copy for backup (the html export layout button and
export graph button corresponding backend) for the newest htmls, with verification."

**Script:** `analysis/44_export_network_backups.py`.
**Provenance:** DROCAT `50af0c1`, **`drocat_dirty: false`** — a clean tree, so these backups and the
views they describe are quotable under §5. (The head moved twice during the day; `43`'s live
generation `20261007_173315` was drawn on `f1ebc7e`.)

## What was exported, by whom

Not a hand-written JSON: each file is the **byte output of the viewer's own button handler**, run in
headless Chrome over a temporary harness copy of the view.

* `exportLayout()` — the **📤 Export Layout** button: `{version: "2.0", type: "network-state",
  timestamp, layout: {id: {x,y}}, state: captureNetworkState(), metadata}`.
* `exportGraph()` — the **📤 Export Graph** button: `{version, timestamp, nodes[], edges[],
  settings, metadata}` where each node carries `data + position + classes + style` and each edge
  `data + classes + style`, and `settings` carries the live `groupDefaults`, `customGroups`,
  `edgeWidthScaling`, `arrowSize/fontSize/nodeSize`, `metric`, `edgeFilter` and `labelFontColor`.

The harness intercepts the download rather than imitating it: `URL.createObjectURL` is swapped for a
capture and `HTMLAnchorElement.prototype.click` stubbed, then the two functions are called **as the
buttons call them**. It waits first for the baked state to land — every node at its authored
position — because an export of a half-applied view would be a bad backup.

## The eight files, beside their views

| View (`20261007_173315` generation) | `-layout-bak.json` | `-graph.json` |
| --- | --- | --- |
| `data/clock_validated_expanded/MCNS_validated_SMP227_network` | 9,216 B `6a2c976748db…` | 13,616 B `be08ff5d3671…` |
| `data/clock_validated_expanded/MCNS_validated_CB4091_SMP217_network` | 27,421 B `16fcf68b1b2d…` | 55,355 B `4a272c91dc2b…` |
| `figures/type_mapper-flow_network-pptsafe` | 21,528 B `6a0057c55403…` | 46,037 B `b552db159c27…` |
| `figures/type_mapper-mapping_graph` | 84,305 B `73afad0c1cf7…` | 154,121 B `61304dc1c4d7…` |

Naming follows the convention `09` set for the arranged layout beside a view
(`…-layout-bak.json`); the graph copy is `…-graph.json`. All eight are written **verbatim from the
captured bytes and re-hashed** — the manifest cites what the button produced, not a
re-serialization of it.

## Verified

1. **The layout is a v2 network-state of THIS graph** — `version 2.0`, `type network-state`,
   `state.positions` ids set-equal to the view's nodes (9/31/14/103), and
   `metadata.nodeCount` equal to the same count.
2. **The two position forms agree.** `exportLayout()` still writes the legacy `layout` map for
   older builds; every one of its entries matches `state.positions` to 1e-9 — the invariant `09`
   measured on the 09-28 pair, now gated rather than remembered.
3. **The graph export is the same graph** — node id sets equal, and the edge
   `(source, target, weight)` multisets equal, for all four views.
4. **Colours are consistent across the two forms** — every node's exported
   `style['background-color']` equals the colour the layout state says it should be painted.
5. **The backup restores the figure.** Each exported `state` was applied — through the viewer's own
   `applyNetworkState()` — to the view's **source file**, a page that opens without that
   arrangement (the two `figures/` originals embed no state at all, and the plain `41`/`42` views
   carry their own). Result: all nodes back within **0.5 px**, same colours, same shapes and sizes
   — `round-rectangle` 45×20 for the two validated views and the mapping graph (with its
   hand-set 50/55/75 widths), and the flow network's mixed `ellipse` 120×40 + `round-rectangle`
   100×40. A backup that only describes a figure is a file; this one puts it back.
6. **Probability is absent by design, and that is measured**: `exportGraph()` deletes
   `edgeData.probability` (the handler's own "PROBABILITY SUSPENSION (2026-10-06)" comment), so no
   graph backup carries a probability field — asserted per view rather than assumed from the code.

## Notes for the next reader

* The layout files are **regenerable from the views** by re-running `44`; they are not new
  evidence. The numbers behind the two validated views still come from `41`/`42` and their gates.
* `44` reads the live generation by name (`LIVE_STAMP`). After a `43` re-run, update that constant
  or pass `--view` — the script refuses a missing view rather than exporting an older file.
* One bug in the first draft, caught immediately: `tempfile.TemporaryDirectory()` yields a `str`, so
  `td / "harness.html"` raised `TypeError` before anything was written.
* The backups sit beside their views, so a future `43` generation will produce its own pair; nothing
  here supersedes the `-layout-bak.json` files that `09` filed for the 09-28/10-03 originals — those
  remain the arrangement of the ORIGINAL views, and are what `43` inherits from.

---

# Retention rule the user set afterwards: one layout backup, one live generation

> keep only the layout backup. and keep only the newest htmls (by time stamp). archive the old ones.

**Graph backups removed.** The four `…-graph.json` files (13.6 / 55.4 / 46.0 / 154.1 kB) were
`git rm`'d — they are one `44 --with-graph` away, and that flag is now opt-in: **`44` exports the
layout alone by default**, because that is the backup the user keeps.

**One live generation per family, named with a single stamp.** `41` and `42` used to file their view
under a plain name while `43` filed a stamped copy beside it, so each of those two families had two
live files. The naming rule is now shared: `versioned_name()` moved from `43` into `41` (with
`newest_view()` and `archive_prior_generations()`), and

* `41`/`42` write `<base>-<stamp>.html` and archive every earlier generation of that base — plain
  or stamped — before filing, so a re-run replaces the generation instead of stacking one;
* `43` and `44` name their families (`MCNS_validated_SMP227_network`,
  `MCNS_validated_CB4091_SMP217_network`, `type_mapper-flow_network-pptsafe`,
  `type_mapper-mapping_graph`) and resolve the source through `newest_view()`, so they follow the
  live generation instead of a hard-coded stamp (`44`'s `LIVE_STAMP` constant is gone for that
  reason);
* `43` now archives the generation it re-rendered from, and takes that file's sha **before** the
  move — the same "a path the run itself retires" trap `41` recorded.

**What moved where.** Four older HTMLs went to `archive/2026-10-07_superseded/224622/` by `git mv`,
so each is one rename in history: the two plain-named views
(`MCNS_validated_SMP227_network.html`, `MCNS_validated_CB4091_SMP217_network.html`) and the two
originals `43` was derived from (`type_mapper-flow_network-20260928_113705-pptsafe.html`,
`type_mapper-mapping_graph-20261003_230026.html`). The live set is now exactly four files plus four
layout backups, all `20261007_173315`:

```
data/clock_validated_expanded/MCNS_validated_SMP227_network-20261007_173315{.html,-layout-bak.json}
data/clock_validated_expanded/MCNS_validated_CB4091_SMP217_network-20261007_173315{.html,-layout-bak.json}
figures/type_mapper-flow_network-pptsafe-20261007_173315{.html,-layout-bak.json}
figures/type_mapper-mapping_graph-20261007_173315{.html,-layout-bak.json}
```

**Two things deliberately left alone.** `figures/type_mapper-flow_network-20260928_113705.html` (the
09-28 CDN-load export, a different family base, never in this session's four) and the two
`-layout-bak.json` files `09` filed beside the originals — `43` inherits its arrangement from them
by path and the records cite them, so they stay where the citations point.

**The generation was NOT re-rendered, and that was the point.** Applying the naming change made the
next `41` run produce `…-20261007_230002.html` — on a DROCAT tree that had gone **dirty again**
(a sibling session reopened it), which would have replaced quotable `173315` figures (rendered on
clean `f1ebc7e`/`50af0c1`) with working ones for a naming reason. That run was rolled back: the
`173315` file is restored at its committed bytes (`sha256 d700e3e0b3e2…`, 1,982,107 B, verified
against the manifest), the `230002` artefacts are deleted, and the script change is verified by
`--dry-run` only. The next real regeneration should wait for a clean head.

**The retention moved no pixels — measured, not asserted.** Diffing the live
`MCNS_validated_SMP227_network-20261007_173315.html` (`d700e3e0b3e2…`, 1,982,107 B) against the plain
view it replaces (`72d92b8b3f2b…`, 1,982,090 B) with the stamp normalised gives **6 differing lines and
none of them payload**: the run-derived `LAYOUT_STORAGE_KEY`, the `graphName`, and the baked state's
`zoom`/`pan` — the last being the deliberate non-inheritance `43` records. So "archive the old ones"
was a file move over identical figures.

**Records the move reaches.** `2026-10-06_…-smp227-validated-network/`,
`2026-10-07_…-expanded-cpdn3-network/` and `2026-10-07_…-rerender-network-views/` each carry a short
follow-up saying where the deliverable they cite now lives, so a reader who arrives through an old
citation finds the live file instead of a missing one; `AGENTS.md` §7 rows 41–44, its register, and
`ARTIFACT_INDEX.md` §2.26–§2.28 were re-pointed, and the doc path census against `HEAD` reports
**0 newly-broken** citations (92 / 174 / 103 directory paths in the three docs).

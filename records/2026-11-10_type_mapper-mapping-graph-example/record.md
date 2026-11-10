# 2026-11-10 — the s-CPDN3A neighbourhood of the mapping graph as one standalone example network (`type_mapper-mapping-graph-example`)

**Asked for:** alongside regenerating `figures/type_mapper-mapping_graph-20261007_173315.html`
(the family's rerun, recorded in `records/2026-11-10_type_mapper-rerender-network-views/`), extract
**s-CPDN3A and its connected nodes** into a new network named
`type_mapper-mapping_graph_example-{timestamp}.html`.

**Script:** `analysis/247_mapping_graph_example_network.py --stamp 20261110_221336` (dry-run, then
applied; the same stamp as the generation it extracts from).
**Backend:** DROCAT `c8374433`, **`drocat_dirty: true`** — same working-figure grade as the two
regenerations; re-run after DROCAT commits for a quotable copy. `247` imports `43` (for its
FAMILIES state path and `transfer_payload`) and, through it, `41` (`render_network`,
`payload_arrays`, `read_style_state`, `load_tier_library`, `FIT_ON_LOAD`, `browser_measure`,
`measured_fits`) — nothing copied.

## What the neighbourhood is (gate 1, measured before anything is drawn)

Exactly one node of the 103 carries the label: `1|flywire_FAFB_v783|s-CPDN3A`. Its seven edges
(`edge_42`–`edge_48` in the source payload) reach four male-cns neurons (`CB3118`, `SMP216`,
`SMP228`, `SMP229`) and three banc_v888 neurons (`CB1770`, `CB1791`, `SMP229`) — the 8-node,
7-edge **star** the article's worked example needs, with no edges among the leaves. The script
refuses any shape that is not this star (every extracted edge must touch the centre).

## The example

| Artifact | sha256 | bytes |
| --- | --- | --- |
| `figures/type_mapper-mapping_graph_example-20261110_221336.html` | `60b7a8cdb964…` | 2,534,557 |
| source (the regenerated mapping graph, unchanged by this run) | `61661032e0ad…` | 2,666,944 |

The sub-graph payload is transferred **verbatim** — the extracted nodes/edges keep the source's
element data key for key, and the edges keep their original `edge_42`–`edge_48` ids, which is what
lets the state's per-edge styles re-attach. Key deltas recorded as in `43`: the new render adds
node `shape` and edge `direction`/`edge_alpha`/`ratio_adj`/`refilled`. The view state is subset
from the family's own source (the 2026-10-03 viewer export, via `43`'s FAMILIES entry): positions,
colours, visibility and per-node geometry filtered to the eight ids (types 50×20, neurons 45×20),
`edgeStyles`/`edgeVisibility` filtered to the seven edge ids, `assignedGroups` filtered likewise,
everything global carried whole (group defaults, `globalStyles` incl. font 8 / node 30 / edge
width 3, toggles, `graphName`), `zoom`/`pan`/`timestamp` stripped — the framing comes from the
baked fit, which zooms to 4.37 on the small star. The new file declares the same three
`extraNodeGroups` (BANC `#dc2626`, FAFB `#16a34a`, MCNS `#2563eb`), all with members here, and the
ribbon reads **8 nodes, 7 connections**.

Gates reproduced: the re-render drew the same sub-graph (8 ids / 7 `(source,target,weight)`,
then the source's arrays written verbatim and re-parsed to prove it), 0 external references,
headless Chrome over the filed copy — 8 nodes at their inherited positions within 0.5 px, rendered
box 64..1256 × 218..604 inside the 1320×822 canvas, fills exactly the state's (BANC
`rgb(44,160,44)`, FAFB `rgb(255,127,14)`, MCNS `rgb(31,119,180)`, all @ 0.6), edges at the state's
slate base `rgb(100,116,139)` @ 0.6, 177 kB painted. Screenshot inspected at a 1500 × 1400 window
(176,982 B): the orange s-CPDN3A centre between the four blue male-CNS leaves and the three green
BANC leaves, everything labelled, nothing hidden.

## Notes

* The extracted arrangement is the neighbourhood's own geometry inside the 103-node layout — the
  leaves sit where the user's exported arrangement puts them, and the fit frames just this region.
* The family's live mapping graph is untouched; the example is a new family
  (`type_mapper-mapping_graph_example`), first generation, so there is nothing to archive.
* `43`'s regeneration is what this extracts from; if the mapping graph is re-rendered again, the
  example does not follow automatically — re-run `247` against the new generation.

## Next steps

* The user inspects `figures/type_mapper-mapping_graph_example-20261110_221336.html`.
* Once DROCAT commits the vispath work, re-running `43` (both views) and `247` with fresh stamps
  gives the quotable generation set.

---

# Renamed the same evening (the user, at the s-CPDN3E request)

With a second example coming, the user renamed this one to carry its type:
`git mv figures/type_mapper-mapping_graph_example-20261110_221336.html figures/type_mapper-mapping_graph_example-s-CPDN3A-20261110_221336.html` — bytes unchanged (`60b7a8cdb964…`). `247` now derives the name from the extracted centre
(`type_mapper-mapping_graph_example-<centre>-<stamp>.html`), so the s-CPDN3E run files
`…_example-s-CPDN3E-<stamp>.html`. The manifest above keeps the run-time name as provenance.

Separately noted: a file
`figures/type_mapper-mapping_graph_example-20261110_221336_20261110_223248.html` appeared at
22:32:48 from OUTSIDE this session (not byte-identical to either generation of this record's
figure) — left untouched; it stacks two stamps against the repo's naming rule, and whoever owns it
should fold or archive it.

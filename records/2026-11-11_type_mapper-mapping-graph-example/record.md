# 2026-11-11 — the s-CPDN3E star of the mapping graph as a second standalone example (`type_mapper-mapping-graph-example`)

**Asked for:** "add an example of s-CPDN3E" — the same extraction `247` performed for s-CPDN3A
(records/2026-11-10_type_mapper-mapping-graph-example/), under the renamed scheme
`type_mapper-mapping_graph_example-<centre>-<stamp>.html`.

**Script:** `analysis/247_mapping_graph_example_network.py --center s-CPDN3E`
(`--center` added this run; the name derives from the extracted centre), stamp
`20261111_000601`. **Backend:** DROCAT `c8374433`, **`drocat_dirty: true`** — same
working-figure grade as the regenerations; re-run after DROCAT commits for a quotable copy.

## The neighbourhood (gate 1, measured first)

Exactly one node of the 103 carries the label: `1|flywire_FAFB_v783|s-CPDN3E`. Its four edges
(`edge_79`–`edge_82`) reach two male-cns neurons (`SLP266` w 13, `SLP267` w 10) and two banc_v888
neurons (`CB2901` w 9, `CB2989` w 8) — a 5-node / 4-edge star, no edges among the leaves.

## The example

| Artifact | sha256 | bytes |
| --- | --- | --- |
| `figures/type_mapper-mapping_graph_example-s-CPDN3E-20261111_000601.html` | `fa6dbe4b875a…` | 2,529,379 |
| source (the regenerated mapping graph `…-20261110_221336.html`, unchanged by this run) | `61661032e0ad…` | 2,666,944 |

Everything else is the s-CPDN3A recipe: payload verbatim (edges keep `edge_79`–`edge_82`, so the
state's per-edge styles re-attach; key deltas the new render's node `shape` and edge
`direction`/`edge_alpha`/`ratio_adj`/`refilled`), state subset from the 2026-10-03 viewer export
(5 positions / colours / geometries, 4 edge styles, `assignedGroups` filtered, globals whole,
zoom/pan stripped), baked fit (zoom 5.00, box 175..1145 × 303..519 of 1320×822), same three
`extraNodeGroups` — the ribbon reads **5 nodes, 4 connections**. Gates reproduced: sub-graph
identity before the transfer, 0 external references, headless Chrome ≤ 0.5 px, fills the state's
(BANC green / FAFB orange / MCNS blue @ 0.6), edges slate @ 0.6, 163 kB painted. Screenshot
inspected at 1500 × 1400 (168,647 B): the orange s-CPDN3E centre between the blue male-CNS pair
and the green BANC pair.

## Next steps

* The user inspects `figures/type_mapper-mapping_graph_example-s-CPDN3E-20261111_000601.html`.
* Once DROCAT commits the vispath work, re-run `43` and `247` with fresh stamps for the quotable
  generation set.

---

# Same hour: one example carrying three centres — DN1pA + l-CPDN3 + s-CPDN3E

The user asked for "an example with DN1pA, l-CPDN3, s-CPDN3E". `247` generalized: `--center` now
accepts several labels, and a label may own SEVERAL nodes — **DN1pA exists per dataset as three
type nodes** (`2|banc_v888|DN1pA`, `1|flywire_FAFB_v783|DN1pA`, `0|male-cns:v1.0|DN1pA`) wired
FAFB → MCNS and FAFB → BANC (edge_11/edge_12, w8), so the centre set is five nodes, not three
stars' centres alone. Gate reworked: every extracted edge must touch a centre (leaf-leaf edges
refused), leaves shared between centres are allowed and recorded (here: none). The prior
s-CPDN3E manifest is preserved under its stamp.

`247 --center DN1pA l-CPDN3 s-CPDN3E`, stamp `20261111_015746` →
`figures/type_mapper-mapping_graph_example-DN1pA+l-CPDN3+s-CPDN3E-20261111_015746.html`
(sha256 `9473180c3553…`, 2,536,936 B): **11 nodes / 8 edges** — the DN1pA trio, the l-CPDN3 star
(→ MCNS aMe13 w2, BANC aMe13 w2) and the s-CPDN3E star (→ SLP266 w13, SLP267 w10, CB2901 w9,
CB2989 w8), payload verbatim with the source's edge ids, state subset as always, the DN1pA type
nodes keeping their orange border highlights from the 103-node arrangement. Gates reproduced
(sub-graph identity, 0 external refs, ≤0.5 px, zoom 2.96, box 64..1257 × 311..511 of 1320×822,
170 kB painted); screenshot inspected at 1500 × 1400 (170,425 B): the three components in one
row, BANC (4) / FAFB (3) / MCNS (4). Same working-figure grade (DROCAT `c8374433` dirty).

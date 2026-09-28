# 2026-09-28 — the composed clock mapping graph (`type_mapper-mapping_graph-20260928_113626`)

**Asked for:** save `~/Downloads/clock_neurons_mapping_network.html` to `figures/` and index it
with the type-mapper results.

**Command:** `python analysis/09_bridge_flow_network.py --network-html
~/Downloads/clock_neurons_mapping_network.html --layout
~/Downloads/clock_neurons_mapping_network-layout.json --kind mapping_graph` (dry-run first;
the same ingest serves both source shapes, so nothing about this run is hand-carried).

## What the file is

Its title is **`Mapping graph`** and it is a cytoscape page — i.e. the type-mapping **panel's**
composed multi-pair export, `mapping_graph_<stamp>.html`, written by
`src/comparison/mapping_visualization.py:3071 render_composed_mapping_html` and delivered at
`ui/components/type_mapping_panel.py:1574` (AGENTS-external; see
`docs/ARTIFACT_INDEX.md` §2). It was renamed to `clock_neurons_mapping_network.html` on
download, so the download name is not the producer's name and the export carries no stamp
inside — the stamp here (`20260928_113626`) is the file's **own mtime**, and
`run_manifest.json` records both.

**Census (measured from the file, not from a docstring):** 103 nodes keyed
`<pair-index>|<dataset>|<type>` — **FAFB 21** (prefix `1`, the §0 clock types: `5th-LNv`,
`APDN3`, `DN1a`, `DN1pA–E`, …), **male-CNS 40** (prefix `0`), **BANC 42** (prefix `2`) — over
**87 edges**. No name repeats within a dataset, so a node is one type, not one pair.

## Why those numbers are on the *reach* basis — and how they tie to the nine A−B neurons

The 42 BANC names match `data/raw/type_mapping/FAFB-to-BANC/…/mapping_…_20260928_005147.csv`
exactly (42 distinct target types, zero diff either way), and the 40 male-CNS names match the
same-day male-CNS export exactly. But `docs/AUTO_TYPE_MAPPING.md:533` documents BANC as
**claim `198(39 types)` vs reach `205(42 types)`** — so this graph draws the **reach** tier:
claim *plus* the disclosure ends the decision declined.

That is the same material `10_banc_only_clock_neurons.py` just enumerated neuron-by-neuron:
`:533` names the three reach-only BANC types as "LMTe01/LTe71 — same-name-first rivals of
APDN3; CB3767 — fan-out branch not adopted", and those three types account for **7 of the 9**
A−B neurons (4 + 1 + 2). So the graph's extra BANC types and the deck's A−B panel are one
fact seen twice — a caption that says "42 BANC types" must say *reach*, not *claim*, or it
contradicts the 198 the article cites (§9).

## Saved

| File | Where |
| --- | --- |
| the view (525 KB) | `figures/type_mapper-mapping_graph-20260928_113626.html` (tracked) |
| the arranged layout, 103 keys, saved 13:33 (1 h 57 min after the export) | `user_data/type_mapper_mapping_graph_20260928_113626_layout.json` (tracked — the view is not re-openable as seen without it) |
| manifest + provenance | `records/2026-09-28_type_mapper-mapping_graph-20260928_113626/` |

`09`'s gate for this shape extracts the node ids embedded in the HTML and refuses the pair
unless they equal the layout's keys: measured **103 = 103, zero diff either way**, and both
copies re-hashed SHA-256 against source; re-running is a no-op. The layout is the *later*
arrangement, so the exported HTML's own auto-layout differs from the saved positions — cite
the HTML for what was exported, the layout for what was arranged afterwards.

## Indexed alongside: the viewer's layout backup

`figures/type_mapper-mapping_graph-20260928_113626-layout-bak.json` (20:16, added by the user
beside the filed HTML) is a **later re-save** of the same arrangement: measured against
`user_data/type_mapper_mapping_graph_20260928_113626_layout.json` it holds the **identical 103
positions** and differs only in viewport state — `zoom` 2.0597 → 1.0659, `pan`
`(688.4, −300.2)` → `(749.0, 40.5)`, plus the timestamp. Neither supersedes the other as
evidence: `09`'s gate ran against the 13:33 file, and the backup records how the graph was
actually being viewed later. Kept in `figures/` next to its HTML because that is where the
viewer wrote it and where a reader of the figure will look.

## Not established

Whether male-CNS's 40 is claim or reach on the documented basis: `:533` states the split for
BANC only, and I found no published `claim(n types)` figure for male-CNS to compare 40
against. `provenance.json` reads `drocat_dirty: true` (§5 → working figure, not quotable).

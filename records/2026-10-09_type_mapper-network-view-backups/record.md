# 2026-10-09 — `44`: the seven-view backup set, re-exported on a clean DROCAT

**Question.** `48` was re-rendered on a clean head (see
`records/2026-10-09_type_mapper-mcns-type-level-network/`), so its family's live view changed name and
its backup had to follow. `44` is always run over the WHOLE family set — the record topic is
date-keyed, so a `--view`-narrowed run would write a manifest describing one view into a folder that
already documents seven (the trap this evening's second pass hit).

**Script.** `python analysis/44_export_network_backups.py` — seven views, each exported through the
viewer's own `exportLayout()` in headless Chrome and then restore-gated against the live view with
its baked `__SAVED_LAYOUT__` scripts cut out.

**Versions.** DROCAT `db33395`, **`drocat_dirty: false`** → quotable bytes. The views themselves keep
their own grades from the runs that drew them; a backup is regenerable, and re-exporting one certifies
nothing about the figure it describes.

| view | nodes / edges | layout bytes | sha256 | restore gate |
| --- | --- | --- | --- | --- |
| `MCNS_validated_SMP227_network-20261007_173315` | 9 / 12 | 9,216 | `2b0ac01588e4…` | 9 nodes ≤0.5 px |
| `MCNS_validated_CB4091_SMP217_network-20261007_173315` | 31 / 52 | 27,421 | `21de9990d888…` | 31 nodes ≤0.5 px |
| `BANC_validated_unmatched22_network-20261008_214500` | 56 / 59 | 43,049 | `69a1b8bef919…` | 56 nodes ≤0.5 px, four hues |
| `MCNS_validated_5thsLNv_LNd6_network-20261008_205900` | 7 / 12 | 8,337 | `c54a4d43329f…` | 7 nodes ≤0.5 px, 4 faint / 8 solid |
| **`MCNS_validated_type_level_network-20261009_001000`** | **10 / 7** | **9,281** | `34fb4034a76f…` | **10 nodes ≤0.5 px + all 7 authored edge widths ≤0.05 px** |
| `type_mapper-flow_network-pptsafe-20261007_173315` | 14 / 44 | 21,528 | `153f3549dc81…` | 14 nodes ≤0.5 px, mixed `ellipse` 120×40 |
| `type_mapper-mapping_graph-20261007_173315` | 103 / 85 | 84,305 | `ecbd739bc05d…` | 103 nodes ≤0.5 px, widths 50/55/75 |

`48`'s row is the one that matters beyond arrangement. Its figure's claim is its **edge width** (a
neuron count per edge, authored as a cytoscape style bypass in the state's `edgeGeometry`), so the
restore probe grew per-edge `source`/`target`/`width` and the gate now compares what comes back
against the authored values: 5.0 / 2.143 / 2.143 / 1.071 / 1.071 / 0.714 / 0.714 px, every one within
0.05 px. A backup that reproduced the layout but flattened the widths would have put back a figure
whose ink contradicted its data, and until this pass no gate could have seen that.

The six other backups changed digest for the reason measured on each earlier pass: `timestamp` and
`state.timestamp` only, verified per file against the pre-run copies. `48`'s previous backup
(`…-20261008_235900-layout-bak.json`) retired with the view it describes, into
`archive/2026-10-09_superseded/000557/data/clock_validated_expanded/`.

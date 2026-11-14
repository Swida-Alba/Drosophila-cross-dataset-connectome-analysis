# 201 — clock → superclass hop-layer view  (2026-11-02)

**Question.** Can the 4–7 clock→DN hops be shown with a few intermediate
nodes instead of 107 relay types, without a giant `cb_intrinsic` hub?

**Method.** Aggregate each intermediate position of the 77 strict ACh
paths by MCNS `superclass` (cb_intrinsic / descending_neuron /
ascending_neuron / vnc_intrinsic), keeping clock relays as a separate
`clock_relay` class. Each path token at position h becomes `H<h> · class`;
consecutive positions are not collapsed. Edges only move from clock → H1,
Hh → Hh+1, or Hh → DN, so the view is acyclic. Node color = superclass;
edge width = strict path count; no on-edge hop labels. The source
`10_strict_paths.csv` and MCNS neuron table are used directly.

**Answer.** **24 nodes / 42 edges**:
**6 clocks + 14 superclass-layer nodes (H1–H6) + 4 ACh DNs**.
The 14 intermediate nodes are:
- `cb_intrinsic`: 5 layer nodes (H1–H5), 60/76/60/59/47 path occurrences;
- `descending_neuron`: 3 layer nodes (H3–H5);
- `ascending_neuron`: 3 layer nodes (H4–H6);
- `vnc_intrinsic`: 1 layer node (H4);
- `clock_relay`: 2 layer nodes (H1/H2; 17/1 paths).

All **77** strict paths are represented; intermediate counts are 3–6
(class-sequence lengths 3–6). The acyclic gate passes: every edge moves
forward in layer order. `H1 cb_intrinsic` and `H2 cb_intrinsic` carry the
bulk of the flow; `H3 descending` and `H4 ascending` branch before the
DNs. Downstream DN→leg-MN classes remain on the primary page.

**Page.**
`figures/clock-to-MN_all-excitatory_superclass-hop_network.html`;
preview `figures/..._preview.png` (1800×1250, right panel hidden).
**Tables.** `tables/11_superclass_hop_nodes.csv` (24),
`12_superclass_hop_edges.csv` (42), `13_superclass_hop_paths.csv` (77),
`14_superclass_hop_relay_map.csv` (107), `15_superclass_hop_summary.csv`.
**Script.** `analysis/201_clock_to_MN_superclass_hop_view.py`
**Provenance.** DROCAT `e087fd53ecec2d6a3945ea92f3308dbcb0db7258`, clean.

**Validation.** 24 nodes / 42 edges; 14 H nodes; max intermediates 6;
all 77 paths; 107 relay types (105 non-clock + 2 clock relays); acyclic
gate passes (no backward/same-layer edge). Hover on a layer node gives
its class, relay-type count and top members; hover on an edge gives path
count and layer/class transition. The primary page's 15/15 conservation
gate and per-pair hop values are unchanged; this view is structural and
does not add a conservation claim.

**Caveats.** `cb_intrinsic` still dominates the flow even when split by
layer; the view hides individual relay identity and is not an anatomical
hierarchy. Clock relays are a separate class. The page does not show the
5 leg-MN classes; use `clock-to-MN_all-excitatory_network.html` for the
full clock→DN→leg-MN network. Class assignment is MCNS `superclass`;
unknowns would be refused (none here). No on-edge hop labels.

## Outputs

- `data/clock-paths-32types/clock-to-MN_all-excitatory/tables/11_superclass_hop_nodes.csv`
- `tables/12_superclass_hop_edges.csv`
- `tables/13_superclass_hop_paths.csv`
- `tables/14_superclass_hop_relay_map.csv`
- `tables/15_superclass_hop_summary.csv`
- `figures/clock-to-MN_all-excitatory_superclass-hop_network.html`
- `figures/clock-to-MN_all-excitatory_superclass-hop_network_preview.png`
- `superclass_hop_manifest.json`

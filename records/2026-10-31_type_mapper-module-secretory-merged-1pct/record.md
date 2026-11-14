# Merged `secretory` family at 1 % (2026-10-31)

**Question.** The module design treats `secretory` as one family, while the
execution emits nine `secretory_*` groups. Merge the nine 1 % groups into one
family view per direction, keeping each substance group as an independent
node (never one merged node), and give the output the same FAFB+MCNS shared
network treatment as the photo→clock lane.

**Scope.** 32-type clock lane only; the 21-type module tree is unchanged.

**Inputs.** The stored 1 % group productions
`data/processed/clock_network_32types_paths/clock_net_module_paths_1pct_v1/`
(`route_paths_type.csv`, `module_input_mapping.json`) and the canonical 32-type
clock map. No new pathfinding: `162` re-selects and renders the stored paths.

**Output family view.** `clock-to-secretory_1pct_shared.html` is the exact
canonical FAFB+MCNS shared set at the realized 1 % gate with BANC direct edge
finding at ≥3 synapses:

- **7,393 shared paths / 1,440 edges / 428 nodes**
- **762 BANC-supported edges**, 678 shared edges without BANC support
- six independent secretory target nodes: `CAPA`, `DH44`, `NSC_unknown`,
  `DILP`, `DMS`, `Hugin`; 30 clock source types
- no 5 % page: the strongest shared path is **2.985 %**

`ITP`, `CRZ` and `DH31` have no FAFB+MCNS shared path at 1 % and therefore do
not appear as isolated nodes.

**Input family view.** `secretory-to-clock_1pct_network.html` is an
**FAFB-only diagnostic**, top-3 per `(secretory group, clock target)` pair:
**447 paths / 587 edges / 272 nodes / 275 BANC-supported edges**, with five
FAFB source groups (`CRZ`, `DH31`, `DH44`, `DILP`, `DMS`). It is not an
FAFB+MCNS shared page: the stored production has **FAFB 31,329 / MCNS 0 /
BANC 23,168** mapped secretory input paths, so MCNS has no secretory→clock
path at 1 %.

**Rule.** Independent substance nodes; type-level nodes are not collapsed.
Clock nodes use the 32-type palette, input sources `#5096e6` at 0.8, output
targets `#b43030` at 0.8, relays grey. Edge opacity follows the 1 % ladder
(1–5 % 0.3, 5–10 % 0.6, >10 % 1.0). BANC support is direct edge finding only;
solid = supported, dashed = absent.

**Deliverable.** `data/clock-paths-32types/modules/1pct_secretory/`:
`figures/{input,output}/*.html`, `tables/{input,output}/secretory_*`,
`tables/module_network_summary.csv`, `tables/pair_budget.csv`,
`tables/module_thresholds.csv`, `source_data/`, `README.md`.
Per-substance pages under `../1pct_sparse/` and `../3pct/` remain drill-downs.

**Provenance.** Re-selection/render and the BANC direct fetch ran on DROCAT
`5727693e` with `drocat_dirty: true` (uncommitted vispath label-fit files).
The path tables are the stored 1 % production data; the dirty flag applies to
the header/direct-fetch/render tree, not to a new pathfinding run. Treat the
page counts as working figures until DROCAT is committed and the view rerun.

**Rerun.** `python analysis/162_module_secretory_merged.py`.

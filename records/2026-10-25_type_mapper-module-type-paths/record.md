# 105 — type-level module paths  (2026-10-25)

**Question.** Label every kept module neuron by its
type-mapper-resolved type, grouped by module, and find
type-level paths to/from the clock.

**Rule.** Type label = `<module group>::<canonical key>`.
The group-level production bounds are inherited, so every
pair is `validation_cap` (no type-specific discovery).
Top-1000 per type pair, >=3 synapses, **simple revisit policy**,
exact realized min_ratio_adj > 1 %.

**Counts.** Input: FAFB **404,894** / MCNS **462,152** / BANC **65,852**
paths, **1,678/1,813/984** pairs, all top-k certified. Output
non-descending: FAFB **1,543,059** / MCNS **1,354,699** / BANC
**993,002**, all top-k certified. Output descending: FAFB **3,925,294**
/ MCNS **4,453,573** / BANC **3,917,387**, 470/479/458 target types; the
50 M cap leaves top-k uncertified. Every production has
`chain_revisit=0`. `secretory_DILP::IPC` has **3,477** FAFB input
paths; MCNS has the IPC neurons but no accepted path.

**Outputs.** `type_catalog.csv`, `mappings/type_*_mapping.json`,
`scope/*/type_scope_*.csv`, `production/*/*/route_paths_type.csv`,
`gate_*.csv`.

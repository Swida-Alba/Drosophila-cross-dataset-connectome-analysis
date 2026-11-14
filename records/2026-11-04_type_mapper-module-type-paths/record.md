# 105 — type-level module paths  (2026-11-04)

**Question.** Label every kept module neuron by its
type-mapper-resolved type, grouped by module, and find
type-level paths to/from the clock.

**Rule.** Type label = `<module group>::<canonical key>`.
The group-level production bounds are inherited, so every
pair is `validation_cap` (no type-specific discovery).
Top-1000 per type pair, >=3 synapses, type-simple, exact
realized min_ratio_adj > 3 %.

**Outputs.** `type_catalog.csv`, `mappings/type_*_mapping.json`,
`scope/*/type_scope_*.csv`, `production/*/*/route_paths_type.csv`,
`gate_*.csv`.

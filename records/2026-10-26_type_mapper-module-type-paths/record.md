# 105 — type-level module paths  (2026-10-26)

**Question.** Label every kept module neuron by its
type-mapper-resolved type, grouped by module, and find
type-level paths to/from the clock.

**Rule.** Type label = `<module group>::<type key>`; EB uses the ER
family, FB uses the mapper key or the normalized FAFB family. The sleep
module is removed (ER5/ER2 -> EB, AstA1 -> other_peptidergic); EB/FB are
input-only. The group-level production bounds are inherited, so every
pair is `validation_cap` (no type-specific discovery).
Top-1000 per type pair, >=3 synapses, type-simple, exact
realized min_ratio_adj > 3 %.

**Outputs.** `type_catalog.csv`, `mappings/type_*_mapping.json`,
`scope/*/type_scope_*.csv`, `production/*/*/route_paths_type.csv`,
`gate_*.csv`.

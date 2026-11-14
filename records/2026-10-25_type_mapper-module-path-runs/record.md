# 103 — module input/output path productions  (2026-10-25)

**Question.** Run the Stage-0 module groups to/from the 21
clock types at top-1000 per pair.

**Rule.** One combined input and one combined output
production per volume; >=3 synapses, type-simple, exact
realized `min_ratio_adj > 3 %`; input allows clock relays;
output stops at the first module target. The common scope
uses `Lt = max(Lt_i)` and `max_hops = Lt + 1`.

**Counts.** FAFB input: 56,908 paths, 179/378 pairs; MCNS input: 62,625 paths, 207/357 pairs; BANC input: 5,916 paths, 183/399 pairs; FAFB output: 12,090 paths, 183/483 pairs; MCNS output: 7,316 paths, 147/441 pairs; BANC output: 1,055 paths, 119/483 pairs

**Scope.** Input discovery used an 8-hop cap; output discovery used a 6-hop cap because the target groups are large. A capped pair is `validation_cap`, never complete: FAFB input 22 cap / 189 no-path; MCNS input 24 cap / 148 no-path; BANC input 24 cap / 190 no-path; FAFB output 129 cap / 277 no-path; MCNS output 114 cap / 270 no-path; BANC output 129 cap / 277 no-path.

**Outputs.** `run_plan.csv`, `scope/*/scope_common_*.csv`,
`production/*/*/route_paths_type.csv`, and
`production_gate.csv`.

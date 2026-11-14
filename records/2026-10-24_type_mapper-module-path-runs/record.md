# 103 — module input/output path productions  (2026-10-24)

**Question.** Run the Stage-0 module groups to/from the 21
clock types at top-1000 per pair.

**Rule.** One combined input and one combined output
production per volume; >=3 synapses, **`--type-revisit-policy simple`**,
exact realized `min_ratio_adj > 1 %`; input allows clock relays;
output stops at the first module target. All six productions report
`revisit_policy=simple` and `chain_revisit=0`. The common scope
uses `Lt = max(Lt_i)` and `max_hops = Lt + 1`.

**Counts.** FAFB input: 104,190 paths, 315/378 pairs; MCNS input: 105,635 paths, 210/357 pairs; BANC input: 40,959 paths, 251/399 pairs; FAFB output: 185,516 paths, 441/483 pairs; MCNS output: 147,143 paths, 334/441 pairs; BANC output: 61,831 paths, 382/483 pairs

**Scope.** Input discovery used an 8-hop cap; output discovery used a 6-hop cap because the target groups are large. A capped pair is `validation_cap`, never complete: FAFB input 0 cap / 63 no-path; MCNS input 0 cap / 63 no-path; BANC input 0 cap / 63 no-path; FAFB output 181 cap / 19 no-path; MCNS output 180 cap / 19 no-path; BANC output 181 cap / 19 no-path.

**Outputs.** `run_plan.csv`, `scope/*/scope_common_*.csv`,
`production/*/*/route_paths_type.csv`, and
`production_gate.csv`.

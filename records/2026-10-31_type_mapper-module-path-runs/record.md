# 103 — module input/output path productions  (2026-10-31)

**Question.** Run the Stage-0 module groups to/from the 32
clock types at top-1000 per pair.

**Rule.** One combined input and one combined output
production per volume; >=3 synapses, type-simple, exact
realized `min_ratio_adj > 1 %`; input allows clock relays;
output stops at the first module target. The common scope
uses `Lt = max(Lt_i)` and `max_hops = Lt + 1`.

**Counts.** FAFB input: 114,696 paths, 309/544 pairs; MCNS input: 138,392 paths, 288/512 pairs; BANC input: 57,903 paths, 350/576 pairs; FAFB output: 187,771 paths, 507/640 pairs; MCNS output: 190,117 paths, 420/576 pairs; BANC output: 101,829 paths, 504/640 pairs

**Scope.** Input discovery used an 8-hop cap; output discovery used a 6-hop cap because the target groups are large. A capped pair is `validation_cap`, never complete: FAFB input 0 cap / 96 no-path; MCNS input 0 cap / 96 no-path; BANC input 0 cap / 96 no-path; FAFB output 279 cap / 30 no-path; MCNS output 277 cap / 30 no-path; BANC output 279 cap / 30 no-path.

**Outputs.** `run_plan.csv`, `scope/*/scope_common_*.csv`,
`production/*/*/route_paths_type.csv`, and
`production_gate.csv`.

# 103 — module input/output path productions  (2026-10-26)

**Question.** Run the Stage-0 module groups to/from the 21
clock types at top-1000 per pair.

**Rule.** One combined input and one combined output
production per volume; >=3 synapses, type-simple, exact
realized `min_ratio_adj > 3 %`; input allows clock relays;
output stops at the first module target. Directional scope: original
input modules minus sleep + EB/FB; original output modules minus sleep.
The sleep module is removed (ER5/ER2 -> EB, AstA1 -> other_peptidergic);
EB/FB are input-only. The common scope
uses `Lt = max(Lt_i)` and `max_hops = Lt + 1`.

**Counts.** FAFB input: 66,862 paths, 168/357 pairs; MCNS input: 72,802 paths, 186/336 pairs; BANC input: 6,093 paths, 183/378 pairs; FAFB output: 11,621 paths, 151/420 pairs; MCNS output: 7,081 paths, 132/378 pairs; BANC output: 980 paths, 106/420 pairs

**Scope.** Input discovery used an 8-hop cap; output discovery used a 6-hop cap because the target groups are large. A capped pair is `validation_cap`, never complete: FAFB input 0 cap / 189 no-path; MCNS input 2 cap / 148 no-path; BANC input 2 cap / 190 no-path; FAFB output 106 cap / 247 no-path; MCNS output 91 cap / 240 no-path; BANC output 106 cap / 247 no-path.

**Outputs.** `run_plan.csv`, `scope/*/scope_common_*.csv`,
`production/*/*/route_paths_type.csv`, and
`production_gate.csv`.

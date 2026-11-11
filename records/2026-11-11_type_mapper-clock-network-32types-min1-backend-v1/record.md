# 161 — the >=1-synapse backend layer under FMshared_noBANC_min1 (2026-11-11)

**Question.** The 32-type clock network at the synapse ≥1 floor — FAFB and male-CNS re-run one floor below the ≥3 lane; BANC is staged from the ≥3 lane (its release is 3-floored, so BANC support — and therefore "no BANC support" — is threshold-invariant).

**Method.** 140's Network run at `min_synapse_num=1`; 142's union/class reduction on the staged `01` tables; 69's hemisphere run at floor 1; 143's reduction at floor 1 (74's f1 bodyId runs); 141's NT builder on the same f1 runs (no new backend call); 108's cache scan at `FLOOR=1`. The one-interlayer (relay) lane is not run at ≥1 (user, 2026-11-11).

**Groups run:** ['conserved', 'hemi', 'io', 'network', 'nt', 'pairs'].

**Outputs.** `FMshared_noBANC_min1/backend_tables/` (the ≥1 lane-equivalent tables, ≥3 schemas) + the bulk run folders `network_<abbrev>_min1` and `network_<abbrev>_min1hemi`; consumed by `162`.

# 143 — 32-type bodyId coverage and pair strength  (2026-10-28)

**Question.** Same as `74`, on the 32-type regrouping: how much of each label's roster carries an intra-clock connection before and after the ≥3 floor, and how strong is a connected bodyId pair?

**Method.** `74`'s Network runs are bodyId-level, so their `connection_info_bodyId.csv` rows are label-agnostic. The existing `coverage_*_v3_f{1,3}` runs were re-labelled through the 32-type map and passed through `74`'s own functions. The rebuild at 21 labels reproduces the tracked `14`/`15` tables exactly (gated) before the 32 tables are written.

**Coverage at the floor.** flywire_FAFB_v783 f3: 239/242 (98.8%) over 2004 pairs, mean 7.1 synapses; male-cns:v1.0 f3: 240/245 (98.0%) over 2446 pairs, mean 8.1 synapses; banc_v888 f3: 172/198 (86.9%) over 664 pairs, mean 6.3 synapses.

**Outputs.** `14_bodyid_coverage_per_type.csv` (192 rows = 32 labels × 3 volumes × 2 floors), `14_bodyid_coverage_summary.csv`, `15_bodyid_pair_edges_<ds>.csv`, and the four figure files in `data/clock-network-32types/figures/`.

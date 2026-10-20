# 74 — bodyId coverage and bodyId-pair strength  (2026-10-20)

**Question.** Which of each clock type's neurons actually carry an intra-clock connection before and after the >=3-synapse floor, and how strong is a connected bodyId pair — in synapses, and as a share of the posts' own incoming input?

**Script.** `analysis/74_clock_bodyid_coverage.py` (support: `_clock_network_support.py` + `_symmetry_swarm.py`).
**Backend.** Connection > Network at `skip_bodyId=False`, source = target = the 21 settled clock labels through `53`'s LabelMapper, direct edges only; every volume run twice, `min_synapse_num` 1 (pre-floor) and 3 (the article floor).
**Datasets/versions.** flywire_FAFB_v783, male-cns:v1.0, banc_v888.

**Backend gap closed first.** `FindNetwork` attached `connection_ratio_adj` to the type table only, so `connection_info_bodyId.csv` carried just the threshold-free F9 share while `FindAllPaths` already published the conditioned one at bodyId level. DROCAT `c868dd3` mirrors that call for the network export. The gate on the column's presence means a backend regression fails here rather than silently publishing the plain share as the >=3 one.

**Coverage at the floor.** FAFB 239/242 (98.8%) over 2004 pairs, mean 7.1 +/- 0.3 synapses, mean adj share 3.34%; MCNS 240/245 (98.0%) over 2446 pairs, mean 8.1 +/- 0.3 synapses, mean adj share 2.11%; BANC 172/198 (86.9%) over 664 pairs, mean 6.3 +/- 0.4 synapses, mean adj share 4.57%.
**Coverage before the floor.** FAFB 242/242 (100.0%) over 6823 pairs, mean 3.0 +/- 0.1 synapses, mean adj share 0.90%; MCNS 245/245 (100.0%) over 6359 pairs, mean 3.9 +/- 0.2 synapses, mean adj share 0.81%; BANC 172/198 (86.9%) over 664 pairs, mean 6.3 +/- 0.4 synapses, mean adj share 4.57%.

**Reading the pair.** The floor applies to the BODY ID PAIR, not the type-edge (measured: no run has a pair below its own threshold), so the pre-floor pair set is a strict superset and the two coverages are one count at two floors. `connection_ratio` divides by the post's whole incoming mass; `connection_ratio_adj` divides by the mass it receives at or above the floor — which is why BANC's two columns agree (its release is itself 3-floored) while FAFB and male-CNS differ. DROCAT excludes bodyId autapses by default (`537bfc65`) and records the census; this run's tables carry none (BANC's 174 rows / 2,360 synapses are dropped upstream), so the with/without columns coincide.

**Figures.** `clock_bodyid_coverage_by_type.{png,svg}` — 21 types x the 3 volumes in their brain-mesh hues, pre-floor and floor panels side by side, plate order top to bottom. `clock_bodyid_pair_strength.{png,svg}` — mean pair synapses and mean adjusted share per volume, every type-pair mean swarmed behind the centre bar, whiskers = 95% t interval over the volume's pairs. Both follow the lab's SWARM_BAR_PLOT_SPEC (`/Users/apple/Desktop/Learning_Memory/Tmaze_LM_codes/SWARM_BAR_PLOT_SPEC.md`): Arial, editable SVG text, axes-area sizing, no grid, top/right spines hidden, transparent 300 dpi PNG.

**Deliverables.** `14_bodyid_coverage_per_type.csv` (126 rows = 21 types x 3 volumes x 2 floors), `14_bodyid_coverage_summary.csv` (6 rows), `15_bodyid_pair_edges_<ds>.csv` (FAFB 2004 pairs, MCNS 2446 pairs, BANC 664 pairs), and the four figure files.
**Run bulk.** `data/processed/clock_network/coverage_<ds>_<stamp>_f<floor>/` (ignored, regenerable). The pre-floor pair tables stay in the bulk — only their coverage counts are published.
**Next.** `--figure-only` redraws both pages from the tracked tables without re-scoring. The per-pair mass the floor retires is in the bulk pre-floor tables; `65`'s transmitter consistency and `69`'s hemisphere split are the other two readings of the same edges.

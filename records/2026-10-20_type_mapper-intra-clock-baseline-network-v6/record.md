# 63 — intra-clock baseline network  (2026-10-20)

**Question.** Within each volume's own clock population, which of the 21 settled clock types connect directly and how strongly.

**Script.** `analysis/63_intra_clock_network_baseline.py` (support: `analysis/_clock_network_support.py`).
**Backend.** Connection > Network tab — `coana.FindNeuronConnection(...).InitializeNeuronInfo().FindNetwork()`, one run per dataset, `custom_mapping_file` = `53`'s LabelMapper, query = the 21 label chips, `skip_bodyId=True` (direct, type-level).
**Datasets/versions.** flywire_FAFB_v783, male-cns:v1.0, banc_v888 (FAFB `flywire_FAFB_v783`, MCNS `male-cns:v1.0`, BANC `banc_v888`).
**Threshold (user, 2026-10-18).** ALL THREE at synapse>=3. The whole-brain inspection: BANC's released table is itself 3-floored (8,691,309 rows, min 3, 0% below); FAFB (19,773,733 rows, min 1, **66.7% below 3**) and MCNS (25,862,574 rows, min 1, **58.9% below 3**) reach the floor only through the run threshold. This supersedes the 2026-10-17 asymmetric baseline (FAFB/MCNS >=1). `connection_ratio` remains the threshold-free F9 share; `connection_ratio_adj` is the >=3-conditioned share and is the comparable ratio across volumes (equal for BANC, which is itself 3-floored).

**Main results.**
| dataset | neurons | type-edges | min_weight | labels/21 |
|---|---|---|---|---|
| flywire_FAFB_v783 | 242 | 208 | 3.0 | 21 |
| male-cns:v1.0 | 245 | 207 | 3.0 | 21 |
| banc_v888 | 198 | 144 | 3.0 | 21 |

**Deliverables.** `data/clock-network/tables/01_baseline_network_<ds>_type_edges.csv` (`...connection_ratio,nt_type,connection_ratio_adj`) + `01_baseline_network_summary.csv`.
**Run bulk.** backends' folders under ignored `data/processed/clock_network/` (regenerable).
**Next.** `64` cross-dataset conservation; `65` bodyId-level transmitter; `66` re-renders the per-volume pages from these tables.

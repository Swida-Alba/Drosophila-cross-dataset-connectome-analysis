# 63 — intra-clock baseline network  (2026-10-17)

**Question.** Within each volume's own clock population, which of the 21 settled clock types connect directly and how strongly.

**Script.** `analysis/63_intra_clock_network_baseline.py` (support: `analysis/_clock_network_support.py`).
**Backend.** Connection > Network tab — `coana.FindNeuronConnection(...).InitializeNeuronInfo().FindNetwork()`, one run per dataset, `custom_mapping_file` = `53`'s LabelMapper, query = the 21 label chips, `skip_bodyId=True` (direct, type-level).
**Datasets/versions.** flywire_FAFB_v783, male-cns:v1.0, banc_v888 (FAFB `flywire_FAFB_v783`, MCNS `male-cns:v1.0`, BANC `banc_v888`).
**Baseline thresholds (user, 2026-10-17).** FAFB synapse>=1, MCNS synapse>=1, BANC synapse>=3 — full-connection census; cross-dataset comparability is `64`'s density-alignment job.

**Main results.**
| dataset | neurons | type-edges | min_weight | labels/21 |
|---|---|---|---|---|
| flywire_FAFB_v783 | 242 | 356 | 1.0 | 21 |
| male-cns:v1.0 | 245 | 344 | 1.0 | 21 |
| banc_v888 | 198 | 149 | 3.0 | 21 |

**Deliverables.** `data/clock-network/tables/01_baseline_network_<ds>_type_edges.csv` + `01_baseline_network_summary.csv`.
**Run bulk.** backends' folders under ignored `data/processed/clock_network/` (regenerable).
**Next.** `64` cross-dataset conservation; `65` bodyId-level transmitter.

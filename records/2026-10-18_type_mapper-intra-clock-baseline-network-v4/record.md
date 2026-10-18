# 63 — intra-clock baseline network  (2026-10-18)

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

## The connection-ratio inspection (user, 2026-10-18)

The question was whether the exported ratio carries the *adjusted* (threshold-
conditioned) share at BANC's synapse floor of 3. Two DROCAT fixes came out of it;
both are their own commits, and this run is the first at their clean head
(`020c32eb`, `drocat_dirty: false`).

1. **Parity (`af32b2e2`).** The paths flows had always attached
   `connection_ratio_adj`; the Network export did not. It now does. Measured on
   this run: `connection_ratio_adj == connection_ratio` for all 356 / 344 / 149
   rows (max difference 0.0). That equality is arithmetically expected here, not
   a missing computation: BANC's own released connectome is already floored at
   three synapses (`datasets/banc_v888_merged_connections.parquet`: 8,691,309
   rows, **minimum weight 3, zero rows < 3**), so the threshold-free F9
   denominator (`min_weight=1`) *is* the >=3 denominator; FAFB and male-CNS run
   at threshold 1, where equality is definitional. Example: `s-LNv -> l-CPDN3`
   (weight 3) divides by 1274 at both `>=1` and `>=3`; the exported ratio is
   3/1274 = 0.002355. The column is kept as the audit trail and as the value
   that would move if a future dataset carried sub-threshold edges.

2. **Denominator roster (`020c32eb`).** Inspecting the implied denominator
   (`weight / connection_ratio`) exposed a real defect: for BANC labels that also
   name a native type, the F9 fetch used the native *type's* mass instead of the
   label-mapper group's roster. `APDN3` (7 native members vs the label's 12) was
   divided by 2571 instead of 3711; `DN1pA` (9 vs 8) by 700 instead of 609. Both
   are fixed by resolving every mapper label through the run's roster. On this
   run exactly **14 of 149** BANC ratios changed (7 cells into APDN3, 7 into
   DN1pA); every other BANC value, and every FAFB / male-CNS value, is identical
   to the v3 generation, and all weights are identical.

**Verification.** For every post label the implied denominator is a single
number per type; `weight / ratio` equals the mapped roster's incoming mass
(APDN3 3711, DN1pA 609, l-CPDN3 1274); every ratio is <= 1. The superseded v3
record is at `archive/2026-10-18_superseded-clock-ratio-denominators/records/`.


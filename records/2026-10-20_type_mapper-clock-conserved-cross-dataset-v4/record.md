# 64 — cross-dataset clock conservation  (2026-10-20)

**Question.** Which clock↔clock connections are conserved between FAFB and male-CNS; does BANC agree; which 1-interlayer paths route only through non-clock neurons.
**Script.** `analysis/64_clock_conserved_cross_dataset.py`.
**Backend.** Cross-dataset > Paths (`ComparisonAnalyzer`), `overall_mapping_json` = `53`'s LabelMapper, query = 685 settled bodyIds, `skip_bodyId=True`; regimes standard>=3 and auto density-alignment.

**Main results (distinct edges).**
| run | mode | interlayer | union | conserved FAFB∧MCNS | BANC agrees | nonclock kept/dropped |
|---|---|---|---|---|---|---|
| a3_std_t3_d0 | standard | 0 | 256 | 174 | 117 | None/None |
| fm_std_t3_d0 | standard | 0 | 241 | 174 | None | None/None |
| a3_auto_d0 | auto | 0 | 256 | 174 | 117 | None/None |
| a3_auto_d1 | auto | 1 | 3585 | 1401 | 644 | 4359/2648 |
| fm_auto_d0 | auto | 0 | 241 | 174 | None | None/None |
| fm_auto_d1 | auto | 1 | 3473 | 1403 | None | 3762/2186 |

**Density alignment.** auto mode installs per-query aligned tiers (e.g. `aligned_density=4.365` -> FAFB6/MCNS7/BANC3); `02b_..._aligned.csv` is query-tagged and `05_density_alignment.csv` is the tier witness. The auto `threshold=3` query reproduces the standard census exactly.
**Deliverables.** `02_`, `02b_`, `03_`, `04_`, `05_`, `06_cross_dataset_run_census.csv`, `conserved_<run>.csv`.
**Autapses (DROCAT `537bfc65`).** The Paths pipeline used to drop bodyId self-edges implicitly while the Network tab kept them, so BANC read 144 edges here and 149 there. Since `537bfc65` both tabs exclude autapses by default (`exclude_autapses=True`), the census is recorded in each run's all_attributes.json, and the two tabs now agree on the edge set.

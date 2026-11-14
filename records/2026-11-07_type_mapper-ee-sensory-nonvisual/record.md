# 232 — non-visual sensory E→E input  (2026-11-07)

**Question.** Of the two-layer E→E (L2→L1→clock, both ACh) input to the clock, how much is sensory other than vision?

**Method.** Aggregation over `187`'s `14_ee_input_by_type.csv`; a row is non-visual sensory by its modality cell_class or sensory superclass. No path recounted.

**Result.** Two-layer E→E (L2 cell_class): non-visual sensory = **13,714.5 mean weight = 4.10%** of the E→E total (334,326.5). By modality: humidity (HRN) **2.10%**; temperature (TRN) **1.43%**; olfaction (ORN) **0.28%**; gustation (LB/PhG) **0.21%**; unknown sensory **0.09%**. Top types: HRN_VP1l 5,959; TRN_VP2 2,331; TRN_VP3a 1,780; HRN_VP4 489; HRN_VP5 488; TRN_VP3b 373. **Source-based recount (clock-paths-32types, `208`):** attributing whole paths to their sensory source (thermo_hygro + sensory_ascending), sensory = **1,402/3,789 = 37.00%** of all-excitatory input and **6,028/29,170 = 20.67%** of shared input — far above the two-layer label because sensory relayed via central ACh neurons is counted as central there (`233`).

**Outputs.** `tables/16_ee_sensory_nonvisual_by_modality.csv`, `tables/17_ee_sensory_nonvisual_by_type.csv`, `tables/18_sensory_source_proportion.csv`.

**Caveats.** The published `sensory_other` category undercounts this set (MCNS maps cb_sensory to central); this cut uses the modality cell_class and is a superset. Thermo/hygro dominate; anatomy, not physiology.

**Provenance.** DROCAT `0437e855dda5d341720bd3e20de7a84178f09042`, dirty=False; script `analysis/232_ee_sensory_nonvisual.py`; source `187`.

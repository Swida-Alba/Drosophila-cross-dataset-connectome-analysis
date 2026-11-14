# 203/206 — all-ACh module summary at 3 %  (2026-11-09)

**Question.** The modular all-excitatory summary gated at min adjusted ratio >= 3 % (the 1 % summary's threshold raised).

**Result.** 35 nodes / 32 edges / 89 all-ACh paths. Input: HRNs/TRNs 59, DNs 18, ANs 12 (boundary paths). **Output: 0** — no clock->module all-excitatory path survives >= 3 % (CAPA is the only 3 % output shared module and is peptidergic; descending and amine output shared sets are empty at 3 %). 203 untruncated all-ACh paths 382 -> 59 after ilPN exclusion, clock-clock truncation and the excitatory-clock filter; 206 adds the >= 3 % DN/AN reciprocal inputs.

**Provenance.** DROCAT `f5afdd4e01497fdf37721fd811ede4a8a48c7cf3`, dirty=False; scripts `analysis/203_module_allACh_summary.py` and `analysis/206_module_allACh_combined.py` with `--threshold 0.03 --lane module-summary-3pct`.

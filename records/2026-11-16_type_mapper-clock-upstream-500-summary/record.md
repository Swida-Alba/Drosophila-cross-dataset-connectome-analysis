# 258 — 12-type 500-synapse bilateral summary (2026-11-16)

**Question.** The 12 FM-shared upstream types above 500 mean clock
synapses, summarized on strict bilateral cells only.

**Result.** 12 types, 58 FM-shared edges over
27 clock types; 56 FAFB +
52 MCNS strict bilateral cells and 24 BANC support cells. Coverage reaches
199/242 FAFB and 212/245 MCNS clock neurons.

**Rule.** Selection: whole-type `synapses_fm_mean > 500` (`29`).
Every summary value: strict bilateral cells only, matching the
14-type folder. The three types outside the shipped 14 — aMe4,
MeVPaMe1, MeVPMe12 — are computed with the same 204/208/230
functions; the nine shared types are gated against the published
14 values.

**Provenance.** DROCAT `ba000de75ca41d3d88c401ec31edaad9ad5ba807`, dirty=False; script
`analysis/258_bilateral_500_summary.py`.

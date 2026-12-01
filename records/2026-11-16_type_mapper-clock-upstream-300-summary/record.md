# 298 — 20-type 300-synapse bilateral summary (2026-11-16)

**Question.** The 20 FM-shared upstream types above 300 mean clock
synapses, summarized on strict bilateral cells only.

**Result.** 20 types, 75 FM-shared edges over
29 clock types; 92 FAFB +
96 MCNS strict bilateral cells and 41 BANC support cells. Coverage reaches
207/242 FAFB and 218/245 MCNS clock neurons.

**Rule.** Selection: whole-type `synapses_fm_mean > 300` (`29`).
Every summary value: strict bilateral cells only, matching the
14-type folder. The nine types outside the shipped 14 — aMe4,
MeVPaMe1, MeVPMe12, aMe8, MeVP15, SMP373, SMP161, SMP338 and
aMe9 — are computed with the same 204/208/230 functions; the 11
shared types are gated against the published
14 values.

**Provenance.** DROCAT `ba000de75ca41d3d88c401ec31edaad9ad5ba807`, dirty=False; script
`analysis/298_bilateral_300_summary.py`.

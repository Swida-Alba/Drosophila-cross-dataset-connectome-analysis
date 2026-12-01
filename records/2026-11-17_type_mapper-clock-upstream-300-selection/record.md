# 297 — bilateral upstream types above 300 synapses (2026-11-17)

**Question.** Which FM-shared upstream types have an aggregated
to-clock synapse count above 300, and what is their strict bilateral
cell membership?

**Result.** 20 types: SMP082, SMP517, aMe4, SLP270, SMP523, SMP509, MeVPaMe1, aMe12, MeVPMe12, AN05B101, DNpe053, AVLP594, aMe9, SMP373, aMe8, MeVP15, SMP582, SMP338, SMP161, PRW041.
75 FM-shared edges over 29 clock types;
92 FAFB + 96 MCNS strict bilateral cells and
41 BANC support cells. Entered vs the shipped 14: MeVP15, MeVPMe12, MeVPaMe1, SMP161, SMP338, SMP373, aMe4, aMe8, aMe9; dropped: MeVPLo2, SMP285, SMP538.

**Rule.** `synapses_fm_mean  > 300` from `29`, whole-type scope.
Membership and downstream summaries use strict bilateral cells only,
matching `bilateral-upstream-summary/`.

**Provenance.** DROCAT `ba000de75ca41d3d88c401ec31edaad9ad5ba807`, dirty=False; script
`analysis/297_bilateral_300_selection.py`.

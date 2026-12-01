# 257 — bilateral upstream types above 500 synapses (2026-11-16)

**Question.** Which FM-shared upstream types have an aggregated
to-clock synapse count above 500, and what is their strict bilateral
cell membership?

**Result.** 12 types: SMP082, SMP517, aMe4, SLP270, SMP523, SMP509, MeVPaMe1, aMe12, MeVPMe12, AN05B101, DNpe053, AVLP594.
58 FM-shared edges over 27 clock types;
56 FAFB + 52 MCNS strict bilateral cells and
24 BANC support cells. Entered vs the shipped 14: MeVPMe12, MeVPaMe1, aMe4; dropped: MeVPLo2, PRW041, SMP285, SMP538, SMP582.

**Rule.** `synapses_fm_mean > 500` from `29`, whole-type scope.
Membership and downstream summaries use strict bilateral cells only,
matching `bilateral-upstream-summary/`.

**Provenance.** DROCAT `ba000de75ca41d3d88c401ec31edaad9ad5ba807`, dirty=False; script
`analysis/257_bilateral_500_selection.py`.

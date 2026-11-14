# 208 — top-10 + hub upstream symmetry (2026-11-05)

**Question.** For each individual strict bilateral upstream neuron
of the top-10 + hub types, what is contralateral/ipsilateral clock
synapse ratio?

**Result.** FAFB: n=55, median=1.10, 25 <1, 0 =1, 30 >1; MCNS: n=54, median=0.96, 28 <1, 1 =1, 25 >1; pooled: n=109, median=1.03, 53 <1, 1 =1, 55 >1.

**Merged datasets.** Pooled aggregate factor 0.936 (11,250/12,023); contra-biased: SMP538 2.03, SMP523 1.87, MeVPLo2 1.32; ipsi-biased: PRW041 0.68, SMP285 0.67, aMe12 0.29.

**Method.** Strict bilateral cells of the 14 top-10_hub types;
ipsi = same-soma-side clock synapses; contra = opposite-side;
factor = contra / ipsi; raw synapse weights, autapses removed.

**Provenance.** DROCAT `e83097109a5976fc45406ad6981ff9b4b44a5e10`,
dirty=False; script
`analysis/208_top10_hub_symmetry.py`.

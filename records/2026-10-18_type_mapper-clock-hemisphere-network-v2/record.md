# 69 — hemisphere-aware intra-clock network  (2026-10-18)

**Question.** Split the baseline intra-clock network by soma side: which type-edges are ipsilateral (L→L & R→R) and which contralateral (L→R & R→L), and which are conserved across the two directions of their class.

**Script.** `analysis/69_clock_hemisphere_network.py` (support: `analysis/_clock_network_support.py`).
**Backend.** Connection > Network tab — `coana.FindNeuronConnection(...).InitializeNeuronInfo().FindNetwork()` with `separate_hemispheres=True` (type labels suffixed `_L`/`_R`/`_U`) and `symmetry_analysis=True`, which writes `hemisphere_symmetry/` (`symmetry_ipsi.csv`, `symmetry_contra.csv`, `symmetry_summary.json`, `conserved_edges.csv`, `unconserved_edges.csv`, `pairwise_strength.csv`, `type_counts_by_role.csv`). The unconserved filter stayed OFF so both directions are measured.
**Datasets/versions.** flywire_FAFB_v783, male-cns:v1.0, banc_v888.
**Baseline thresholds (same as 63).** FAFB synapse>=1, MCNS >=1, BANC >=3.

**Results.**
| dataset | neurons L/R/U | ipsi L · R · union · conserved | contra LR · RL · union · conserved | ipsi J | contra J |
|---|---|---|---|---|---|
| flywire_FAFB_v783 | 120/122/0 | 302 · 315 · 342 · 275 | 172 · 161 · 208 · 125 | 0.804 | 0.601 |
| male-cns:v1.0 | 123/122/0 | 273 · 282 · 315 · 240 | 165 · 158 · 200 · 123 | 0.762 | 0.615 |
| banc_v888 | 99/93/6 | 110 · 97 · 134 · 73 | 40 · 41 · 54 · 27 | 0.545 | 0.500 |

**Definitions.** Ipsilateral = same-side type-edge; the conserved ipsilateral pair is present in BOTH L→L and R→R. Contralateral = cross-side; conserved = present in BOTH L→R and R→L. `conserved` is DROCAT's presence flag; its `ratio` is min(weight_a, weight_b) / max(weight_a, weight_b) over the mirror pair.

**Side-less neurons.** The backend keeps `_U` neurons, but a U-touching edge belongs to neither class. Excluded U-touching rows: flywire_FAFB_v783 0 edges / 0 synapses; male-cns:v1.0 0 edges / 0 synapses; banc_v888 26 edges / 155 synapses. FAFB and MCNS are fully sided; BANC's side-less neurons are the only exclusion.

**Deliverables.** `12_hemisphere_ipsi_<ds>.csv` and `12_hemisphere_contra_<ds>.csv` (DROCAT mirror tables verbatim, presence flags as 1/0), `12_hemisphere_summary.csv` (per volume), `12_hemisphere_conserved_edges.csv` (the conserved sets: class, base pair, weight_a/weight_b — ipsi a=L b=R, contra a=L→R b=R→L).
**Run bulk.** `data/processed/clock_network/network_<abbrev>_<stamp>/` (ignored, regenerable).
**Next.** A cross-dataset comparison of the conserved classes can be pivoted from `12_hemisphere_conserved_edges.csv`.

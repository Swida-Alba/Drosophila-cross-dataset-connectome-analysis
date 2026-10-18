# 69 — hemisphere-aware intra-clock network  (2026-10-19)

**Question.** Split the baseline intra-clock network by soma side: which type-edges are ipsilateral (L→L & R→R) and which contralateral (L→R & R→L), and which are conserved across the two directions of their class.

**Script.** `analysis/69_clock_hemisphere_network.py` (support: `analysis/_clock_network_support.py`).
**Backend.** Connection > Network tab — `coana.FindNeuronConnection(...).InitializeNeuronInfo().FindNetwork()` with `separate_hemispheres=True` (type labels suffixed `_L`/`_R`/`_U`) and `symmetry_analysis=True`, which writes `hemisphere_symmetry/` (`symmetry_ipsi.csv`, `symmetry_contra.csv`, `symmetry_summary.json`, `conserved_edges.csv`, `unconserved_edges.csv`, `pairwise_strength.csv`, `type_counts_by_role.csv`). The unconserved filter stayed OFF so both directions are measured.
**Datasets/versions.** flywire_FAFB_v783, male-cns:v1.0, banc_v888.
**Thresholds (user, 2026-10-18).** ALL THREE at synapse ≥3. The whole-brain inspection that motivated it: BANC's release is itself 3-floored (8,691,309 rows, min 3, 0% below), while FAFB (19,773,733 rows, min 1, **66.7% below 3**) and male-CNS (25,862,574 rows, min 1, **58.9% below 3**) are not — so only the two run thresholds change. 63's asymmetric baseline remains its own operation.

**Results.**
| dataset | neurons L/R/U | ipsi L · R · union · conserved | contra LR · RL · union · conserved | ipsi J | contra J |
|---|---|---|---|---|---|
| flywire_FAFB_v783 | 120/122/0 | 161 · 165 · 192 · 134 | 58 · 65 · 81 · 42 | 0.698 | 0.519 |
| male-cns:v1.0 | 123/122/0 | 158 · 168 · 190 · 136 | 85 · 74 · 103 · 56 | 0.716 | 0.544 |
| banc_v888 | 99/93/6 | 110 · 97 · 134 · 73 | 40 · 41 · 54 · 27 | 0.545 | 0.500 |

**Conserved in ALL three volumes.** Restricting each class to pairs whose mirror pair is conserved in FAFB **and** male-CNS **and** BANC leaves **55 ipsi** and **23 contra** pairs (`13_hemisphere_conserved_all_datasets.csv`). The figure value is the mean over the three volumes of min(weight_a, weight_b) — the mass the weaker side carries. The weakest volume's value rides along as `min_dataset_weight`.

**Definitions.** Ipsilateral = same-side type-edge; the conserved ipsilateral pair is present in BOTH L→L and R→R. Contralateral = cross-side; conserved = present in BOTH L→R and R→L. `conserved` is DROCAT's presence flag; its `ratio` is min(weight_a, weight_b) / max(weight_a, weight_b) over the mirror pair.

**Side-less neurons.** The backend keeps `_U` neurons, but a U-touching edge belongs to neither class. Excluded U-touching rows: flywire_FAFB_v783 0 edges / 0 synapses; male-cns:v1.0 0 edges / 0 synapses; banc_v888 26 edges / 155 synapses. FAFB and MCNS are fully sided; BANC's side-less neurons are the only exclusion.

**Figures.** Two heatmaps (plate order, clustering off) and THREE networks over the all-three conserved sets — one combined (42 hemisphere nodes), one ipsilateral and one contralateral (each collapsed to 21 type-level nodes, no side suffix): `data/clock-network/figures/clock_hemisphere_ipsi_conserved_all_heatmap.html`, `data/clock-network/figures/clock_hemisphere_contra_conserved_all_heatmap.html`, `data/clock-network/figures/clock_hemisphere_conserved_all_42node_network.html`, `data/clock-network/figures/clock_hemisphere_ipsi_conserved_all_network.html`, `data/clock-network/figures/clock_hemisphere_contra_conserved_all_network.html`. The combined network has **42 nodes**, every clock type as `<type>[L]` and `type` (the right side carries no suffix), grouped **L-L, R-R, R-L, L-R** with one hue per group and a footer legend; the two class networks collapse the mirror halves to **21 nodes — one per clock type, no suffix** — with the ipsilateral edges (55 pairs) in the ipsi hue and the contralateral edges (23 pairs) in the contra hue. Every node is filled with its **page-1 plate hue** (`user_data/clock_neuron_palette.csv`), with saturation and lightness set off the palette mean (mean S 0.581 x 0.80 = 0.465, mean L 0.591 x 1.21 = 0.715) and the 12 types whose page-1 hues lay within 4° of a neighbour re-spaced to a >= 7° separation (`hue_adjustments_deg` in the run manifest) so every pair is distinguishable; the structural role legend is suppressed because the fills are per type. On the combined page each conserved pair contributes two ipsi edges (L→L, R→R) and two contra edges (R→L, L→R) at the pair's mean conserved strength; on a class page its two mirror edges merge into one type-level edge (mean weight/ratio/ratio_adj). Every edge also carries `ratio` and `ratio_adj` — the mean over the three volumes of that hemisphere edge's own F9 share and ≥3-conditioned share — so the Connection Metric offers Synapse Count / Connection Ratio / Adj. Ratio. Heatmaps are white at 0 to the class hue at the pinned domain (ceil of the max mean to 25).

**Deliverables.** `12_hemisphere_ipsi_<ds>.csv` and `12_hemisphere_contra_<ds>.csv` (DROCAT mirror tables verbatim, presence flags as 1/0), `12_hemisphere_summary.csv` (per volume), `12_hemisphere_conserved_edges.csv` (the per-volume conserved sets), `13_hemisphere_conserved_all_datasets.csv` (the all-three sets and the figure values), and the five figure pages.
**Run bulk.** `data/processed/clock_network/network_<abbrev>_<stamp>/` (ignored, regenerable).
**Next.** Which volume carries the stronger side of an all-three pair is in `13_hemisphere_conserved_all_datasets.csv` (per-volume minima beside the mean); the bodyId pairs behind each type-edge remain `65`'s pass.

**Why v19 (2026-10-19).** The user asked to find the close colours and adjust
them separately, then raise lightness another 10%. Measured page-1 hue gaps:
DN1pC/D 0.15°, s-CPDN3D/E 0.39°, the red trio LNd_CRY-/DN1pE/LNd_CRY+
0.34–1.14°, 5th-LNv/LNd_CRY+_ITP+ 1.64°, LPN/DN1a 2.66°, APDN3/l-CPDN3
3.75°. Twelve types are re-spaced to 8° hue targets — LNd_CRY- 351°,
DN1pE 359°, LNd_CRY+ 7°, DN1pD 15°, DN1pC 23°, LNd_CRY+_ITP+ 31°,
5th-LNv 39°, s-CPDN3D 54°, s-CPDN3E 63°, LPN 267°, DN1a 276°, APDN3 194°;
l-CPDN3 keeps 185.5° and the other eight types keep their page-1 hues. The
targets are 8° apart because the first pass used 7° and measured only 6.18°
after 8-bit hex rounding; the gate now checks the ROUNDED fills. **21/21
fills are distinct, minimum rendered hue gap 7.94°.** S stays 0.80× the mean
= 0.464813; L is 1.21× the mean = 0.714590 (v18's 1.10× plus the further
+10%); the 8-bit fills measure S 0.4658 / L 0.7137. Combined 42/156, ipsi
21/55, contra 21/23; every edge still carries ratio + ratio_adj. The
contralateral page reports 21 nodes / 23 connections in Chrome; screenshot
capture was blocked by the hidden browser surface (viewport 788×880 but
visibilityState=hidden). The two heatmaps changed only in their storage-key
timestamps; the hemisphere summary moved to the v19 run folders; every count
and statistic is unchanged. The first v19 pass (7° targets) is preserved as
`run_manifest-v19.json` beside the final manifest.

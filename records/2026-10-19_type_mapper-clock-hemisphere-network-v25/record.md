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

**Figures.** Two heatmaps (plate order, clustering off) and THREE networks over the all-three conserved sets — one combined (42 hemisphere nodes), one ipsilateral and one contralateral (each collapsed to 21 type-level nodes, no side suffix): `data/clock-network/figures/clock_hemisphere_ipsi_conserved_all_heatmap.html`, `data/clock-network/figures/clock_hemisphere_contra_conserved_all_heatmap.html`, `data/clock-network/figures/clock_hemisphere_conserved_all_42node_network.html`, `data/clock-network/figures/clock_hemisphere_ipsi_conserved_all_network.html`, `data/clock-network/figures/clock_hemisphere_contra_conserved_all_network.html`. The combined network has **42 nodes**, every clock type as `<type>[L]` and `type` (the right side carries no suffix), grouped **L-L, R-R, R-L, L-R** with one hue per group and a footer legend. The page opens on the user's saved arrangement (`user_data/clock_hemisphere_42node_layout.json`, 42 positions saved 2026-10-18T15:07:26Z) baked in after the initial layout; **only the positions** are applied, so the saved state's own colors and filter do not override the new fills. The two class networks collapse the mirror halves to **21 nodes — one per clock type, no suffix** — with the ipsilateral edges (55 pairs) in the ipsi hue and the contralateral edges (23 pairs) in the contra hue. **The two class pages group their edges by the among-dataset mean conserved weight** into **1–20 / 21–50 / 51–100 / >100 synapses** and paint each band in the **same class hex** (`#2F6C8E` ipsi, `#B4553D` contra) with **real line opacity 0.20 / 0.40 / 0.75 / 1.00** per band (the arrowheads are the same colour pre-blended over white, because this Cytoscape build drops alpha from arrow colours). The four bands are **selectable edge groups** in the Groups selector (`1–20 Edges` … `>100 Edges`), with a four-chip footer legend; widths still follow the weight (bin counts: ipsi 12/18/18/7; contra 9/6/6/2). The **ipsilateral page opens on the arrangement** in `user_data/clock_hemisphere_ipsi_layout.json` (21 positions, saved 2026-10-18T17:27:37.264Z), baked in after the initial layout; only positions are applied. A fourth page, the **inter-hemisphere view**, keeps only the right-sourced directions: 55 **R-R** edges, each the mean of its pair's L-L and R-R, and 23 **R-L** edges, each the mean of L-R and R-L (78 edges over the same 42 nodes, fills, metrics and saved arrangement). Every node is filled with its **page-1 plate hue** (`user_data/clock_neuron_palette.csv`), with saturation and lightness set off the palette mean (mean S 0.581 x 0.80 = 0.465, mean L 0.591 x 1.21 = 0.715) and the 12 types whose page-1 hues lay within 4° of a neighbour re-spaced to a >= 7° separation (`hue_adjustments_deg` in the run manifest) so every pair is distinguishable; the structural role legend is suppressed because the fills are per type. On the combined page each conserved pair contributes two ipsi edges (L→L, R→R) and two contra edges (R→L, L→R) at the pair's mean conserved strength; on a class page its two mirror edges merge into one type-level edge (mean weight/ratio/ratio_adj). Every edge also carries `ratio` and `ratio_adj` — the mean over the three volumes of that hemisphere edge's own F9 share and ≥3-conditioned share — so the Connection Metric offers Synapse Count / Connection Ratio / Adj. Ratio. Heatmaps are white at 0 to the class hue at the pinned domain (ceil of the max mean to 25).

**Deliverables.** `12_hemisphere_ipsi_<ds>.csv` and `12_hemisphere_contra_<ds>.csv` (DROCAT mirror tables verbatim, presence flags as 1/0), `12_hemisphere_summary.csv` (per volume), `12_hemisphere_conserved_edges.csv` (the per-volume conserved sets), `13_hemisphere_conserved_all_datasets.csv` (the all-three sets and the figure values), and the five figure pages.
**Run bulk.** `data/processed/clock_network/network_<abbrev>_<stamp>/` (ignored, regenerable).
**Next.** Which volume carries the stronger side of an all-three pair is in `13_hemisphere_conserved_all_datasets.csv` (per-volume minima beside the mean); the bodyId pairs behind each type-edge remain `65`'s pass.

**Why v25 (2026-10-19).** The user asked the networks to use one hex colour
with real opacity rather than four pre-blended hexes. All four bands now carry
the class hex (`#2F6C8E` ipsi, `#B4553D` contra) and a declared per-edge alpha
(0.20 / 0.40 / 0.75 / 1.00); vispath's initial-opacity pass honours it
(DROCAT `6e1b8875`), replacing the page's global 50% default. Each edge's
arrowhead uses the same colour pre-blended over white (`#d5e2e8` / `#acc4d2`
/ `#6391aa` / `#2f6c8e` ipsi and `#f0ddd8` / `#e1bbb1` / `#c7806e` /
`#b4553d` contra), because this build drops alpha from arrow colours. The
legend chips are rgba and show the true alpha; all four bands remain
selectable Groups entries. Verified live in Chrome: every band's line colour
is `rgb(47,108,142)` with `line-opacity` 0.2 / 0.4 / 0.75 / 1 and matching
arrow colours, and the ipsi page still opens on the supplied 21-node layout.
Counts unchanged (ipsi 12/18/18/7, contra 9/6/6/2); the other pages and every
statistic are unchanged (heatmaps keys only). Clean `6e1b8875`,
`drocat_dirty: false`.

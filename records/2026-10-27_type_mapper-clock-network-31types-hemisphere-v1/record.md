# 136 — 31-type hemisphere lane  (2026-10-27)

**Question.** The `69` family on the 31-type regrouping: which clock pairs are conserved across the two mirror directions of their class, ipsilaterally (L→L and R→R) and contralaterally (L→R and R→L)?

**Method.** Three Connection > Network runs with `separate_hemispheres=True` and `symmetry_analysis=True` at the unified ≥3 floor, then `69`'s heatmap/network renderer with the 31-type order. BANC's side-less neurons take `75`'s curated sides.

**Counts.** All-three conserved: **47 ipsi / 22 contra** edges (69 total). Per volume: flywire_FAFB_v783 ipsi 178/295, contra 53/111; male-cns:v1.0 ipsi 191/309, contra 65/144; banc_v888 ipsi 55/176, contra 26/70.

**Outputs.** `12_hemisphere_{ipsi,contra}_<ds>.csv`, `12_hemisphere_summary.csv`, `12_hemisphere_conserved_edges.csv`, `13_hemisphere_conserved_all_datasets.csv`; eight heatmaps and four networks in `data/clock-network-31types/figures/`. The combined page keeps the 21-type filename but embeds 62 hemisphere nodes.

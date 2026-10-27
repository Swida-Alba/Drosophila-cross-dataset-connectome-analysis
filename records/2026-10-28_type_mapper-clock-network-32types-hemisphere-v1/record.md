# 145 — 32-type hemisphere lane  (2026-10-28)

**Question.** The `69` family on the 32-type regrouping: which clock pairs are conserved across the two mirror directions of their class, ipsilaterally (L→L and R→R) and contralaterally (L→R and R→L)?

**Method.** Three Connection > Network runs with `separate_hemispheres=True` and `symmetry_analysis=True` at the unified ≥3 floor, then `69`'s heatmap/network renderer with the 32-type order. BANC's side-less neurons take `75`'s curated sides.

**Counts.** All-three conserved: **47 ipsi / 23 contra** edges (70 total). Per volume: flywire_FAFB_v783 ipsi 184/308, contra 58/116; male-cns:v1.0 ipsi 204/330, contra 71/155; banc_v888 ipsi 56/182, contra 28/72.

**Outputs.** `12_hemisphere_{ipsi,contra}_<ds>.csv`, `12_hemisphere_summary.csv`, `12_hemisphere_conserved_edges.csv`, `13_hemisphere_conserved_all_datasets.csv`; eight heatmaps and four networks in `data/clock-network-32types/figures/`. The combined page keeps the 21-type filename but embeds 64 hemisphere nodes.

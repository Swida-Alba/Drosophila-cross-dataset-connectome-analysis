# 145 — 32-type hemisphere lane  (2026-10-30)

**Question.** The `69` family on the 32-type regrouping: which clock pairs are conserved across the two mirror directions of their class, ipsilaterally (L→L and R→R) and contralaterally (L→R and R→L)?

**Method.** Three Connection > Network runs with `separate_hemispheres=True` and `symmetry_analysis=True` at the unified ≥3 floor, then `69`'s heatmap/network renderer with the 32-type order. BANC's side-less neurons take `75`'s curated sides.

**Counts.** All-three conserved: **52 ipsi / 23 contra** edges (75 total). Per volume: flywire_FAFB_v783 ipsi 185/313, contra 56/119; male-cns:v1.0 ipsi 204/324, contra 73/157; banc_v888 ipsi 58/194, contra 26/71.

**Outputs.** `12_hemisphere_{ipsi,contra}_<ds>.csv`, `12_hemisphere_summary.csv`, `12_hemisphere_conserved_edges.csv`, `13_hemisphere_conserved_all_datasets.csv`; eight heatmaps and four networks in `data/clock-network-32types/figures/`. The combined page keeps the 21-type filename but embeds 64 hemisphere nodes.

**Node colours.** Clock nodes use eleven class hue slots evenly spaced around the wheel (360/11°), single-type slots interleaved so DN1p, s-CPDN3 and APDN3 clear >40°; members of a class are 3° apart. Saturation is half the palette mean (0.336) and lightness 1.20× its mean (0.625); relay nodes stay light grey.

**Edge opacity.** Strength bands 1–20 / 21–50 / 51–100 / >100 synapses render at 10 / 40 / 70 / 100 % line opacity.

**Theme per-volume heatmaps.** The three **ipsi** per-volume pages (`clock_hemisphere_ipsi_conserved_{FAFB,MCNS,BANC}_heatmap.html`) now fill white → the **dataset theme hue** and pin the colormap to **BANC 0–100, FAFB 0–300, MCNS 0–400**. All three open on √ scale with Show Values on, 0 hidden, **8 px** value labels and Square Cells locked. The ipsi consensus page and the four contra pages keep the class hue and the shared per-class domain.

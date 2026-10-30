# 147 — 32-type direct I/O  (2026-10-30)

**Question.** Which non-clock types connect directly to or from each of the 32 clock labels in all three volumes, and which of those partners are shared by FAFB and male-CNS?

**Method.** `108`'s cache scan (≥3 synapses per bodyId pair, type level, >1 % adjusted-ratio gate) and its renderer, pointed at the 32-type label map, order and palette. The clock-clock conservation check against `11_conservation_classes.csv` runs inside `108` and passes at **155** conserved edges.

**Counts.** >1 % conserved I/O edges **299** (144 inputs / 155 outputs) over **150** partners (80 in / 99 out); no-ratio-gate **823**; FAFB∧MCNS shared **2267**. Labels with no >1 % output: DN1pA, l-LNv, s-CPDN3a2.

**Figures.** `clock_io_input_heatmap.html`, `clock_io_input_network.html`, `clock_io_input_shared_FAFB_MCNS_BANC_top10_network.html`, `clock_io_output_heatmap.html`, `clock_io_output_network.html`, `clock_io_output_shared_FAFB_MCNS_BANC_top10_network.html`.

**Outputs.** `data/clock-network-32types/tables/20_direct_io_*` (edges, conserved, shared, summary) and the six I/O pages in `data/clock-network-32types/figures/`.

**Node colours.** Clock nodes use eleven class hue slots evenly spaced around the wheel (360/11°), with single-type slots interleaved between the classes so DN1p, s-CPDN3 and APDN3 clear **>40°** of hue from each other: 5th-LNv + LNd_CRY+_ITP+; other LNd (LNd_CRY+, LNd_CRY−); DN1p A–E; the thirteen s-CPDN3 labels; APDN3 a–d each share one slot with members 3° apart, and every other type is its own slot. Saturation is half the palette mean (0.336) and lightness **1.20× the palette mean (0.625)**; relay nodes stay light grey.

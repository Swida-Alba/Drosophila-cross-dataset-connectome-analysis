# 147 — 32-type direct I/O  (2026-10-30)

**Question.** Which non-clock types connect directly to or from each of the 32 clock labels in all three volumes, and which of those partners are shared by FAFB and male-CNS?

**Method.** `108`'s cache scan (≥3 synapses per bodyId pair, type level, >1 % adjusted-ratio gate) and its renderer, pointed at the 32-type label map, order and palette. The clock-clock conservation check against `11_conservation_classes.csv` runs inside `108` and passes at **155** conserved edges.

**Counts.** >1 % conserved I/O edges **299** (144 inputs / 155 outputs) over **150** partners (80 in / 99 out); no-ratio-gate **823**; FAFB∧MCNS shared **2267**. Labels with no >1 % output: DN1pA, l-LNv, s-CPDN3a2.

**Figures.** `clock_io_input_heatmap.html`, `clock_io_input_network.html`, `clock_io_input_shared_FAFB_MCNS_BANC_top10_network.html`, `clock_io_output_heatmap.html`, `clock_io_output_network.html`, `clock_io_output_shared_FAFB_MCNS_BANC_top10_network.html`.

**Renderer.** Re-rendered on DROCAT `7482f314` (clean): the shaft now ends at the arrowhead base, so a translucent arrowhead no longer double-composites with its own line; overlapping translucent arrows still blend. The Office SVG export merges a straight single-colour shaft and head into one path. Page data, counts and values are unchanged.

**Outputs.** `data/clock-network-32types/tables/20_direct_io_*` (edges, conserved, shared, summary) and the six I/O pages in `data/clock-network-32types/figures/`.

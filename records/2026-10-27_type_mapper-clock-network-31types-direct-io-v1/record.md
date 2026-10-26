# 138 — 31-type direct I/O  (2026-10-27)

**Question.** Which non-clock types connect directly to or from each of the 31 clock labels in all three volumes, and which of those partners are shared by FAFB and male-CNS?

**Method.** `108`'s cache scan (≥3 synapses per bodyId pair, type level, >1 % adjusted-ratio gate) and its renderer, pointed at the 31-type label map, order and palette. The clock-clock conservation check against `11_conservation_classes.csv` runs inside `108` and passes at **137** conserved edges.

**Counts.** >1 % conserved I/O edges **285** (137 inputs / 148 outputs) over **149** partners (79 in / 99 out); no-ratio-gate **793**; FAFB∧MCNS shared **2241**. Labels with no >1 % output: DN1pA, l-LNv, s-CPDN3a2, s-CPDN3ab1, s-CPDN3bd1.

**Figures.** `clock_io_input_heatmap.html`, `clock_io_input_network.html`, `clock_io_input_shared_FAFB_MCNS_BANC_top10_network.html`, `clock_io_output_heatmap.html`, `clock_io_output_network.html`, `clock_io_output_shared_FAFB_MCNS_BANC_top10_network.html`.

**Outputs.** `data/clock-network-31types/tables/20_direct_io_*` (edges, conserved, shared, summary) and the six I/O pages in `data/clock-network-31types/figures/`.

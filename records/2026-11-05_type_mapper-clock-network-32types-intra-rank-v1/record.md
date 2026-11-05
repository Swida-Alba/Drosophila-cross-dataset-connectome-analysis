# 229 — clock types ranked by intra-clock output and input synapses

**Question.** Which clock types project most to other clock neurons, and which receive the most clock input?

**Method.** Read the 32-type lane's `01_baseline_network_*_type_edges.csv` (direct clock→clock type edges, ≥3 synapses) for FAFB, MCNS and BANC. Output of a type = sum of edge weights with `type_pre` = type; input = sum with `type_post` = type. Same-type edges are included in the headline (they target other cells of the same type); `*_excl_same_type` columns/ranks drop them. Competition ranks per volume; combined rank = rank of the mean of the three per-volume ranks. No DROCAT query; per-type neuron counts from `combined_32types_per-dataset.csv`.

**Top 5 output** (FAFB/MCNS/BANC synapses): DN1pA (2033/3137/891); s-CPDN3d1 (1541/2485/416); 5th-LNv (1585/1221/314); LNd_CRY+_ITP+ (1308/1192/510); DN1a (961/1336/307).

**Top 5 input** (FAFB/MCNS/BANC synapses): DN1pD (1618/2266/602); s-CPDN3d1 (1130/1263/298); DN1pC (917/1059/200); LNd_CRY+_ITP+ (904/1013/528); LPN (645/1135/231).

**Counts.** Intra-clock synapses (same-type in brackets): FAFB 14188 (721), MCNS 19766 (764), BANC 4162 (237).

**Outputs.** `data/clock-network-32types/intra_clock_rank/`: three tables, two PNG + two PPT-safe SVG rank figures, `README.md`, `manifest.json`.

**Caveats.** Absolute totals, not size-normalized (`n_neurons` and `*_per_neuron` are provided). BANC's l-LNv has no outgoing and APDN3b / s-CPDN3d3 no incoming intra-clock edge at ≥3, so they rank last with 0. The naive all-volume sum favours MCNS, the largest intra-clock total; the combined rank weights volumes equally.

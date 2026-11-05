# 229 — clock types ranked by intra-clock synapses and coverage

**Question.** Which clock types project most to other clock neurons, and which receive the most clock input? Which types reach the most distinct clock types in each direction?

**Method.** Read the 32-type lane's `01_baseline_network_*_type_edges.csv` (direct clock→clock type edges, ≥3 synapses) for FAFB, MCNS and BANC. Output of a type = sum of edge weights with `type_pre` = type; input = sum with `type_post` = type. Coverage = number of distinct other clock types with an edge in that direction (same-type excluded). Bilateral coverage counts a partner only when **both its L and R neurons are connected** — output: both partner sides receive (any focal side); input: both partner sides send — from the `12_hemisphere_ipsi/contra` tables; unilateral partner connections are dropped. Same-type edges are included in the synapse headline (they target other cells of the same type); `*_excl_same_type` columns/ranks drop them. Competition ranks per volume; combined rank = rank of the mean of the three per-volume ranks (coverage: rank of the mean count). No DROCAT query; per-type neuron counts from `combined_32types_per-dataset.csv`.

**Top 5 output** (FAFB/MCNS/BANC synapses): DN1pA (2033/3137/891); s-CPDN3d1 (1541/2485/416); 5th-LNv (1585/1221/314); LNd_CRY+_ITP+ (1308/1192/510); DN1a (961/1336/307).

**Top 5 input** (FAFB/MCNS/BANC synapses): DN1pD (1618/2266/602); s-CPDN3d1 (1130/1263/298); DN1pC (917/1059/200); LNd_CRY+_ITP+ (904/1013/528); LPN (645/1135/231); s-CPDN3d2 (737/1063/197).

**Top 5 output coverage** (FAFB/MCNS/BANC types; union): 5th-LNv (28/19/19; union 28); LNd_CRY+_ITP+ (28/20/13; union 29); DN1pB (18/18/15; union 25); s-CPDN3a2 (13/17/11; union 20); l-CPDN3 (14/13/13; union 18).

**Top 5 input coverage** (FAFB/MCNS/BANC types; union): DN1pD (18/19/14; union 21); s-CPDN3c2 (15/15/11; union 21); s-CPDN3d1 (13/17/10; union 18); s-CPDN3d2 (13/15/10; union 19); s-CPDN3ab1 (12/14/10; union 19); s-CPDN3b1 (13/16/7; union 18).

**Top 5 output bilateral coverage** (both partner sides; union): 5th-LNv (20/12/10; union 21); LNd_CRY+_ITP+ (18/15/7; union 21); DN1pA (11/11/7; union 12); DN1pB (13/9/3; union 13); l-CPDN3 (9/10/5; union 11).

**Top 5 input bilateral coverage** (both partner sides; union): DN1pD (15/13/8; union 15); s-CPDN3c2 (9/11/5; union 13); s-CPDN3d2 (9/9/5; union 10); s-CPDN3c1 (7/12/3; union 13); s-CPDN3d1 (8/10/4; union 11).

**Validation.** The FAFB bilateral flags were re-derived independently from `15_bodyid_pair_edges_fafb_v783.csv` + the neuron-index `hemisphere` sides and match the hemisphere-table counts on all 311 non-self type pairs.

**Counts.** Intra-clock synapses (same-type in brackets): FAFB 14188 (721), MCNS 19766 (764), BANC 4162 (237).

**Outputs.** `data/clock-network-32types/intra_clock_rank/`: seven tables, six PNG + six PPT-safe SVG rank/coverage figures, `README.md`, `manifest.json`.

**Caveats.** Absolute totals, not size-normalized (`n_neurons` and `*_per_neuron` are provided). BANC's l-LNv has no outgoing and APDN3b / s-CPDN3d3 no incoming intra-clock edge at ≥3, so they rank last with 0. Bilateral coverage is 0 for l-LNv and APDN3a (output) and l-LNv (input) because no partner has both sides connected. Coverage counts distinct other types only and is tied often; the combined coverage rank uses the mean count. The naive all-volume sum favours MCNS, the largest intra-clock total; the combined rank weights volumes equally.

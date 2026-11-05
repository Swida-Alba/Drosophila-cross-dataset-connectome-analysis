# 229 — clock types ranked by intra-clock synapses and coverage

**Question.** Which clock types project most to other clock neurons, and which receive the most clock input? Which types reach the most distinct clock types in each direction?

**Method.** Read the 32-type lane's `01_baseline_network_*_type_edges.csv` (direct clock→clock type edges, ≥3 synapses) for FAFB, MCNS and BANC. Output of a type = sum of edge weights with `type_pre` = type; input = sum with `type_post` = type. Coverage = number of distinct other clock types with an edge in that direction (same-type excluded). Bilateral coverage counts a partner only when **both its L and R neurons are connected** — output: both partner sides receive (any focal side); input: both partner sides send — from the `12_hemisphere_ipsi/contra` tables; unilateral partner connections are dropped. **FM-shared coverage** counts partner types carried by both FAFB and MCNS at ≥3, expressed as a percentage of the 31 possible other clock types, with cumulative count/percent over the sorted list; `fafb_mcns_jaccard` = shared/union and `fm_bilateral` = bilateral in both volumes. **FM-shared weighted coverage** uses the same support but weights each edge by the mean FAFB+MCNS synapse count; `synapse_pct` and `cumulative_pct` are shares of the total shared mean mass, and `fm_bilateral_synapses` restricts the mass to partners bilateral in both volumes. Same-type edges are included in the synapse headline (they target other cells of the same type); `*_excl_same_type` columns/ranks drop them. Competition ranks per volume; combined rank = rank of the mean of the three per-volume ranks (coverage: rank of the mean count). No DROCAT query; per-type neuron counts from `combined_32types_per-dataset.csv`.

**Top 5 output** (FAFB/MCNS/BANC synapses): DN1pA (2033/3137/891); s-CPDN3d1 (1541/2485/416); 5th-LNv (1585/1221/314); LNd_CRY+_ITP+ (1308/1192/510); DN1a (961/1336/307).

**Top 5 input** (FAFB/MCNS/BANC synapses): DN1pD (1618/2266/602); s-CPDN3d1 (1130/1263/298); DN1pC (917/1059/200); LNd_CRY+_ITP+ (904/1013/528); LPN (645/1135/231); s-CPDN3d2 (737/1063/197).

**Top 5 output coverage** (FAFB/MCNS/BANC types; union): 5th-LNv (28/19/19; union 28); LNd_CRY+_ITP+ (28/20/13; union 29); DN1pB (18/18/15; union 25); s-CPDN3a2 (13/17/11; union 20); l-CPDN3 (14/13/13; union 18).

**Top 5 input coverage** (FAFB/MCNS/BANC types; union): DN1pD (18/19/14; union 21); s-CPDN3c2 (15/15/11; union 21); s-CPDN3d1 (13/17/10; union 18); s-CPDN3d2 (13/15/10; union 19); s-CPDN3ab1 (12/14/10; union 19); s-CPDN3b1 (13/16/7; union 18).

**Top 5 output bilateral coverage** (both partner sides; union): 5th-LNv (20/12/10; union 21); LNd_CRY+_ITP+ (18/15/7; union 21); DN1pA (11/11/7; union 12); DN1pB (13/9/3; union 13); l-CPDN3 (9/10/5; union 11).

**Top 5 input bilateral coverage** (both partner sides; union): DN1pD (15/13/8; union 15); s-CPDN3c2 (9/11/5; union 13); s-CPDN3d2 (9/9/5; union 10); s-CPDN3c1 (7/12/3; union 13); s-CPDN3d1 (8/10/4; union 11).

**Top FM-shared output coverage** (FAFB∩MCNS; % of 31): 5th-LNv 19 (61.3%; F/M 28/19); LNd_CRY+_ITP+ 19 (61.3%; F/M 28/20); DN1pB 15 (48.4%; F/M 18/18); l-CPDN3 13 (41.9%; F/M 14/13); DN1pA 12 (38.7%; F/M 14/13); s-CPDN3a2 12 (38.7%; F/M 13/17); s-CPDN3d2 12 (38.7%; F/M 12/19); s-CPDN3e2 12 (38.7%; F/M 13/15).

**Top FM-shared input coverage** (FAFB∩MCNS; % of 31): DN1pD 16 (51.6%; F/M 18/19); s-CPDN3d1 12 (38.7%; F/M 13/17); s-CPDN3b1 12 (38.7%; F/M 13/16); s-CPDN3d2 11 (35.5%; F/M 13/15); s-CPDN3c2 11 (35.5%; F/M 15/15); s-CPDN3ab1 11 (35.5%; F/M 12/14).

**Top FM-shared output synapses** (mean FAFB+MCNS mass): DN1pA 2,556 (16.4%); s-CPDN3d1 1,970 (12.6%); 5th-LNv 1,330 (8.5%); LNd_CRY+_ITP+ 1,200 (7.7%); DN1pB 1,125 (7.2%).

**Top FM-shared input synapses** (mean FAFB+MCNS mass): DN1pD 1,906 (12.2%); s-CPDN3d1 1,164 (7.5%); LNd_CRY+_ITP+ 945 (6.1%); DN1pC 938 (6.0%); s-CPDN3d2 875 (5.6%).

**Cumulative FM-shared coverage.** Top 5 count rows hold 32.4% of all output links (top 10 56.0%, top 16 78.8%); top 5 input rows hold 25.7% (top 10 46.9%, top 16 68.5%). Weighted by synapses, the top 5 rows hold 52.4% of output mass (top 10 73.0%, top 16 88.5%) and 37.3% of input mass (top 10 61.2%, top 16 82.9%).

**Validation.** The FAFB bilateral flags were re-derived independently from `15_bodyid_pair_edges_fafb_v783.csv` + the neuron-index `hemisphere` sides and match the hemisphere-table counts on all 311 non-self type pairs. The per-volume coverage equals the non-self row/column non-zero support of the three `clock_network_*_heatmap.html` matrices on all 192 type×volume×direction checks; the FM-shared count is the FAFB∩MCNS overlap of the FAFB and MCNS heatmap supports. The FAFB/MCNS heatmap cell sums over the shared partners equal the weighted masses on all 128 checks; the shared set carries 91.7% of FAFB and 92.1% of MCNS intra-clock synapses.

**Counts.** Intra-clock synapses (same-type in brackets): FAFB 14188 (721), MCNS 19766 (764), BANC 4162 (237).

**Outputs.** `data/clock-network-32types/intra_clock_rank/`: eleven tables, twelve PNG + twelve PPT-safe SVG rank/coverage figures, `README.md`, `manifest.json`.

**Caveats.** Absolute totals, not size-normalized (`n_neurons` and `*_per_neuron` are provided). BANC's l-LNv has no outgoing and APDN3b / s-CPDN3d3 no incoming intra-clock edge at ≥3, so they rank last with 0. Bilateral coverage is 0 for l-LNv and APDN3a (output) and l-LNv (input) because no partner has both sides connected. FM-shared coverage uses only FAFB∩MCNS (BANC excluded from that sort) and requires the directed edge in both volumes; percentages use 31 possible partner types. Weighted mass uses the mean FAFB+MCNS edge weight (total shared mean mass 15,606; FAFB 13,009 / MCNS 18,203). Coverage counts distinct other types only and is tied often; the combined coverage rank uses the mean count. The naive all-volume sum favours MCNS, the largest intra-clock total; the combined rank weights volumes equally.

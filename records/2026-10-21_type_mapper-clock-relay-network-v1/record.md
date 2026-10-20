# 79 — the relay network (one non-clock neuron, no direct synapse)  (2026-10-21)

**Question.** Which clock type pairs connect only through a single non-clock relay neuron — no direct synapse at any weight — in **all three datasets**, and how strong are those relayed connections?

**Method.** `77`'s per-volume pair tables give the strongest one-interlayer path per pair (non-clock intermediate, no direct synapse); a pair enters the network only if it qualifies in FAFB, male-CNS AND BANC (13 pairs). Per volume the path's `min_weight` is the synapse count, the weaker hop's plain ratio the connection ratio, and the weaker hop's >=3-conditioned ratio the adjusted ratio; each edge carries the mean of the three metrics over the volumes. Node fills are the family's normalized plate-page-1 palette.

**Figure.** `data/clock-network/figures/clock_one_interlayer_conserved_network.html` — 21 nodes / 13 edges; the Connection Metric offers **Synapse Count / Connection Ratio / Adj. Ratio**, and the hover names the three relay neurons.

**The 13 pairs.** `l-CPDN3→l-LNv` (175.7 syn, via cM08c/MeVC20/cM08c); `s-LNv→DN1pA` (145.0 syn, via CB2443/SLP316/CB2443); `DN1a→LNd_CRY-` (33.0 syn, via SLP368/SLP368/SLP270); `LNd_CRY-→l-CPDN3` (20.3 syn, via SMP346/SMP346/SMP346); `s-LNv→DN1pE` (18.3 syn, via CB1984/CB1057/CB1984); `LNd_CRY+→l-CPDN3` (18.0 syn, via SMP346/SMP346/AstA1); `DN2→DN1pE` (17.7 syn, via CB1984/CB1057/SLP397); `DN2→LPN` (14.7 syn, via CB1984/CB1057/CB1344); `DN1a→DN1pA` (14.3 syn, via SLP270/aMe8/SLP270); `DN1pE→APDN3` (12.7 syn, via SMP339/AVLP594/CB3709); `s-CPDN3C→l-CPDN3` (8.7 syn, via SMP168/SMP582/SMP582); `l-CPDN3→DN2` (6.3 syn, via SLP364/AstA1/CB2443); `DN1pE→LNd_CRY+_ITP+` (6.0 syn, via CB3709/SMP082/CB3709).

**Basis.** The hop ratios come from the canonical 77 run's `clock_net_one_interlayer_v1` per-dataset `connections_edge.csv`; the paths themselves are `77`'s tracked tables.

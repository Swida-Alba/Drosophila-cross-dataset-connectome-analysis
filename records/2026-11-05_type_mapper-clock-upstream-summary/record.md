# 218 — top-10 + hub bilateral upstream summary (2026-11-05)

**Question.** One table per upstream type of the `top10_hub`
network: ipsi/contra clock synapses and symmetry factor, clock
coverage by type and by neuron, cumulative coverage, and the
outgoing share that reaches clock neurons — at the whole-type
FM-shared scope, which is now also the network's scope.

**Result.** The 14 types cover **27/32 clock
types** and **198/242 FAFB + 208/245 MCNS clock neurons**
(83.4 % mean). Pooled symmetry
0.936 (11,250 contra /
12,023 ipsi). To-clock share of all outgoing
synapses 9.42 % (10.55 % for the top-10,
6.27 % for the 4 hub-only additions); 43/68 FM-shared edges
BANC-supported.

**Method.** Rows ranked by clock-neuron coverage; coverage counted
as distinct clock bodyIds on the type's FM-shared edges (>=3
synapses, autapses removed); symmetry from `20`; outgoing share
over every synapse of every cell of the type.

**Scope.** The fan-in columns are the whole-type FM-shared set: 
`14` holds 68 edges for these 14 types, equal to the same
types' 68 edges in `10` (gated equal). `205` formerly clipped
a hub-only type to its edges into the three hub clocks, which made
`21`'s MeVPLo2 row read as a one-clock-type input while `228`'s
table `34` counted three; the user took the whole-type reading as
the real one on 2026-11-04, the clip was dropped, and the clipped
generation moved to `archive/2026-11-04_superseded-top10hub-
hubscope/`. The four edges that added back:
(MeVPLo2->s-CPDN3a1, MeVPLo2->APDN3c, aMe12->APDN3c, DNpe035->s-CPDN3d2).

**Provenance.** DROCAT `e83097109a5976fc45406ad6981ff9b4b44a5e10`,
dirty=False; script
`analysis/218_top10_hub_upstream_summary.py`.

# 77 — clock connections through one non-clock neuron, no direct synapse  (2026-10-21)

**Question.** Which clock type pairs connect only through a single non-clock relay neuron — no direct synapse at any weight — and how strong is the relayed connection?

**Method.** One Complete-Paths run of the Paths backend (`ComparisonAnalyzer`, `path_mode='all'`, `pathfinding='StrongestFirst'`, `max_interlayer=1`, standard `>=3`, source = target = the 685 clock bodyIds of the 21 settled types). Paths with one intermediate whose type is NOT a clock type are kept; a pair is dropped if the dataset has a direct clock->clock synapse between the two types at ANY weight (raw-cache scan), the literal 'no direct synapses' rule. Strength is the bottleneck `min_weight` of the two hops.

**Counts.** FAFB **55 pairs / 155 paths** over 78 relays (dropped 1624 clock-relay paths, 339 direct-synapse pairs); strongest bottleneck 124 synapses, median 6; MCNS **62 pairs / 253 paths** over 115 relays (dropped 1742 clock-relay paths, 334 direct-synapse pairs); strongest bottleneck 335 synapses, median 10; BANC **171 pairs / 517 paths** over 145 relays (dropped 621 clock-relay paths, 132 direct-synapse pairs); strongest bottleneck 110 synapses, median 5.

**Strongest per volume.**
- FAFB: APDN3->DN1pE via SMP202 (124+154, bottleneck 124); s-LNv->DN1pA via CB2443 (538+118, bottleneck 118); DN1a->l-LNv via cM08c (111+190, bottleneck 111); APDN3->DN1pD via SMP202 (124+96, bottleneck 96); l-CPDN3->l-LNv via cM08c (88+201, bottleneck 88)
- MCNS: l-CPDN3->l-LNv via MeVC20 (335+1184, bottleneck 335); l-CPDN3->s-LNv via MeVC20 (335+687, bottleneck 335); s-LNv->DN1pA via SLP316 (403+256, bottleneck 256); LNd_CRY+_ITP+->s-LNv via MeVC20 (111+687, bottleneck 111); DN1pE->DN1pC via SLP411 (109+130, bottleneck 109)
- BANC: DN1a->l-LNv via cM08c (119+110, bottleneck 110); l-CPDN3->l-LNv via cM08c (104+110, bottleneck 104); l-CPDN3->s-LNv via cM08c (89+157, bottleneck 89); DN1a->s-LNv via cM08c (88+157, bottleneck 88); s-CPDN3A->LNd_CRY+ via SMP161 (115+75, bottleneck 75)

**Qualifying in >= 2 volumes.** 51 type pairs (`16_one_interlayer_shared.csv`); the per-volume bottlenecks are NULL where a volume has no such path.

**Floor disclosure.** `direct_synapse_pairs_dropped` counts every pair dropped because of a direct synapse at any weight; `subfloor_only_pairs_dropped` is the subset that would have qualified under the weaker rule 'no direct synapse at >= 3' — FAFB 133 / male-CNS 129 / BANC 0 (BANC has no sub-3 edge at all; its five autapse-only self-cells are direct at >= 3 in the raw cache but absent from the run under DROCAT's autapse rule).

**Deliverables.** `16_one_interlayer_paths_<ds>.csv`, `16_one_interlayer_pairs_<ds>.csv`, `16_one_interlayer_summary.csv`, `16_one_interlayer_shared.csv`.
**Run bulk.** data/processed/clock_network/clock_net_one_interlayer_v1 (ignored).

# 80 — R7/R8 photoreceptors to the clock, complete paths  (2026-10-21)

**Question.** Which type-level routes lead from R7 and R8 photoreceptors to the 21 settled clock types in FAFB, male-CNS and BANC, at synapse >= 3 and at most three intermediate layers — and what do the budgeted Complete pipeline and the corridor (Fast) lane each recover?

**Method.** One cross-dataset Complete-Paths run (`path_mode='all'`, `pathfinding='StrongestFirst'`, `max_interlayer=3`, standard `>=3`, `corridor_mode='both'`). Source = every R7/R8-family bodyId of the three volumes; target = the 685 clock bodyIds of `53`'s LabelMapper. Native naming is kept in the census; R7/R8 are grouped post hoc.

**Source census.**
```
          dataset volume        group  native_type  n_neurons  n_with_outgoing  n_with_incoming  outgoing_synapses  incoming_synapses  included_in_paths                                            note
flywire_FAFB_v783   FAFB           R7           R7       1333             1331             1331             244770              66293               True                                                
flywire_FAFB_v783   FAFB           R8           R8       1339             1338             1338             253013              50786               True                                                
    male-cns:v1.0   MCNS           R7          R7p        332              332              332              48557              31585               True                                                
    male-cns:v1.0   MCNS           R7          R7y        482              482              482              63036              43220               True                                                
    male-cns:v1.0   MCNS           R7          R7d         82               82               82              16923               9182               True                                                
    male-cns:v1.0   MCNS           R7   R7_unclear        404              384              404              49857              33839               True                                                
    male-cns:v1.0   MCNS           R8          R8p        330              330              330              61246              25290               True                                                
    male-cns:v1.0   MCNS           R8          R8y        481              481              481              85311              31221               True                                                
    male-cns:v1.0   MCNS           R8          R8d         76               76               76              12161               7087               True                                                
    male-cns:v1.0   MCNS           R8   R8_unclear        442              440              440              65984              28083               True                                                
    male-cns:v1.0   MCNS R7R8_unclear R7R8_unclear         85               39               77                481                570              False R7/R8-lineage unclear; belongs to neither group
        banc_v888   BANC           R7           R7        924              924              922              94046              29426               True                                                
        banc_v888   BANC           R7          R7p          1                1                1                188                 42               True                                                
        banc_v888   BANC           R7          R7y          1                1                1                 17                 84               True                                                
        banc_v888   BANC           R7   R7_unclear          2                2                2                268                196               True                                                
        banc_v888   BANC           R8           R8        914              911              899              92075              17420               True                                                
        banc_v888   BANC           R8   R8_unclear          1                1                1                 45                 32               True                                                
```
male-CNS's `R7R8_unclear` is excluded from both groups and disclosed above; no other volume carries it.

**Run accounting (budgeted mode).** FAFB: tau 8, budget bitten True, paths_complete False, edge budget applied False; MCNS: tau 9, budget bitten True, paths_complete False, edge budget applied False; BANC: tau 3, budget bitten False, paths_complete True, edge budget applied False.

**Corridor lane.** FAFB: complete; MCNS: complete; BANC: complete. The corridor table is a sampled witness table of validated type-level corridors, not a bodyId path census and not a connection weight; route-only rows are therefore 'not in the budgeted output', not 'absent from the true path set'.

**Results per volume.** FAFB 42/42 group-pairs over 21/21 clock types; union 12548 unique type paths (budgeted 11616, corridor 2423); MCNS 42/42 group-pairs over 21/21 clock types; union 20510 unique type paths (budgeted 14768, corridor 9366); BANC 42/42 group-pairs over 21/21 clock types; union 36270 unique type paths (budgeted 36262, corridor 1478).

**Top five group-pairs per volume (by best bottleneck).**
- FAFB: R8->l-LNv via aMe12 (545 synapses, 650 paths, 1-4 hops); R8->APDN3 via aMe12 (361 synapses, 1147 paths, 2-4 hops); R7->s-LNv via aMe12 (312 synapses, 244 paths, 2-4 hops); R7->LNd_CRY+_ITP+ via aMe12 (287 synapses, 557 paths, 2-4 hops); R8->LNd_CRY+_ITP+ via aMe12 (287 synapses, 517 paths, 2-4 hops)
- MCNS: R7->l-LNv via Dm9 (789 synapses, 1144 paths, 1-4 hops); R8->l-LNv via aMe12 (789 synapses, 1107 paths, 1-4 hops); R7->s-CPDN3E via aMe12 (692 synapses, 499 paths, 2-4 hops); R8->s-CPDN3E via aMe12 (671 synapses, 547 paths, 2-4 hops); R8->s-CPDN3A via aMe12 (615 synapses, 799 paths, 2-4 hops)
- BANC: R8->s-LNv via Unknown (132 synapses, 412 paths, 3-4 hops); R8->APDN3 via Unknown (112 synapses, 2342 paths, 2-4 hops); R8->s-CPDN3A via Unknown (112 synapses, 1607 paths, 2-4 hops); R8->l-LNv via Unknown (110 synapses, 1483 paths, 2-4 hops); R8->5th-LNv via Unknown (88 synapses, 1308 paths, 2-4 hops)

**Typed-relay sensitivity.** FAFB 0 of 14039 kept paths use an `Unknown` relay, and 42/42 group-pairs keep a typed route; MCNS 0 of 24134 kept paths use an `Unknown` relay, and 42/42 group-pairs keep a typed route; BANC 8852 of 37740 kept paths use an `Unknown` relay, and 42/42 group-pairs keep a typed route. `18_r7r8_clock_typed_only.csv` gives each pair's typed path count and best typed bottleneck; quote that value when the relay's identity matters.

**Deliverables.** `18_r7r8_census.csv`, `18_r7r8_clock_pairs_<ds>.csv`, `18_r7r8_clock_targets_<ds>.csv`, `18_r7r8_clock_summary.csv`, `18_r7r8_clock_shared.csv`, `18_r7r8_budgeted_vs_corridor.csv`, `18_r7r8_clock_typed_only.csv`, `18_r7r8_clock_top_paths.csv`.
**Run bulk.** data/processed/clock_network/clock_net_r7r8_to_clock_v1 (ignored); full kept path tables under its `tables/`.

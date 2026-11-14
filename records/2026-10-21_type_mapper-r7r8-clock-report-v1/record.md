# 81 — R7/R8 clock report and three-metric networks  (2026-10-21)

**Question.** Re-emit the saved `80` run as the DROCAT Paths pair report plus 2×21 network pages that expose synapse count, plain connection ratio and the ≥3-conditioned adjusted ratio on every edge.

**Method.** `paths_pair_report.generate_paths_pair_report(run, root_report=False)` is the UI runner's post-run hook; it writes one `path_report.html` and `paths_pair_breakdown/` per delegate. The four vispath pages use the best typed route per pair; adjusted ratios are computed from each delegate's `connection_type.csv` because the budgeted path table has no `ratios_adj` column. A hop's adjusted share is its realized mass over the type edge's conditioned denominator (`hop_weight / (type_weight / connection_ratio_adj)`), which reproduces the path table's plain ratios exactly; the type edge's own adj ratio is not the path's adj ratio. BANC's adj equals plain because its graph is built at the ≥3 floor.

**Top five pairs per volume (best typed route).**
- FAFB: R8->l-LNv 545 syn (r=0.005123, adj=0.00904) via R8->Tm5c->aMe4->l-LNv; R8->APDN3 361 syn (r=0.03092, adj=0.04177) via R8->Mi15->aMe19b->MTe46->APDN3; R7->s-LNv 312 syn (r=0.001668, adj=0.002029) via R7->Mi9->MLt5->cM08c->s-LNv; R7->LNd_CRY+_ITP+ 287 syn (r=0.02885, adj=0.04372) via R7->aMe12->aMe22->aMe8->LNd_CRY+_ITP+; R7->l-CPDN3 287 syn (r=0.02885, adj=0.04372) via R7->aMe12->aMe22->aMe8->l-CPDN3
- MCNS: R7->l-LNv 789 syn (r=0.01104, adj=0.01226) via R7y->L3->Dm20->MeVPMe12->l-LNv; R8->l-LNv 789 syn (r=0.01225, adj=0.01534) via R8y->Mi4->Dm20->MeVPMe12->l-LNv; R7->s-CPDN3E 692 syn (r=0.08135, adj=0.1072) via R7d->MeTu2a->Cm18->MeVP15->s-CPDN3E; R8->s-CPDN3E 671 syn (r=0.03105, adj=0.0397) via R8y->Mi15->Cm4->MeVP14->s-CPDN3E; R8->s-CPDN3A 615 syn (r=0.004044, adj=0.005904) via R8y->Tm5c->aMe4->aMe3->s-CPDN3A
- BANC: R8->s-LNv 132 syn (r=0.01744, adj=0.01744) via R8->Mi15->aMe19b->cM08c->s-LNv; R8->APDN3 112 syn (r=0.01744, adj=0.01744) via R8->Mi15->aMe19b->MTe46->APDN3; R8->s-CPDN3A 112 syn (r=0.01744, adj=0.01744) via R8->Mi15->aMe19b->MTe46->s-CPDN3A; R8->l-LNv 110 syn (r=0.01744, adj=0.01744) via R8->Mi15->aMe19b->cM08c->l-LNv; R8->5th-LNv 88 syn (r=0.01744, adj=0.01744) via R8->Mi15->aMe19b->aMe8->5th-LNv

**Metric ranges.** FAFB 29-545 syn, ratio 0.00167-0.108, adj 0.00203-0.142; MCNS 72-789 syn, ratio 0.00158-0.102, adj 0.00216-0.195; BANC 6-132 syn, ratio 0.00143-0.0471, adj 0.00143-0.0471.

**Deliverables.** `data/clock-paths/reports/clock_r7r8_to_clock/report.html`; `data/clock-paths/figures/clock_r7r8_to_clock_{FAFB,MCNS,BANC,conserved}_network.html`; `19_r7r8_clock_best_paths.csv`, `19_r7r8_clock_network_edges.csv`, `19_r7r8_clock_report_summary.csv`; the three DROCAT `path_report.html` explorers in the run folder.

**Basis.** The DROCAT Pair Explorer drops untyped relays, so its path counts are below `18_r7r8_clock_summary.csv`'s all-path counts (BANC 36,262 → 24,617). The networks are typed-only; the hover carries the all-paths best separately. The budgeted lane is tau 8/9/3; the corridor lane is a sampled witness table.

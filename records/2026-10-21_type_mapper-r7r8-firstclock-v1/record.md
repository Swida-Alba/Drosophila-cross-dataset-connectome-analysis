# 85 — first clock layer, grouped R7/R8, adj network  (2026-10-21)

**Question.** Which R7/R8 routes reach the **first layer** of clock neurons after dropping every clock→clock connection, and do the three volumes agree when male-CNS R7*/R8* use the R7/R8 labels?

**Rule.** R7 family `R7/R7p/R7y/R7d/R7_unclear` → **R7**; R8 family `R8/R8p/R8y/R8d/R8_unclear` → **R8**; `R7R8_unclear` unchanged. A kept input path has exactly one clock token and it is the final node; clock→clock paths and edges are dropped. The symmetric output rule is exactly one clock token, at the source.

**Method.** Derived type-level relabel/filter of `84`. Paths collapse to the strongest realization per grouped path; type edges remove clock→clock, off-first-layer and untyped endpoints, then aggregate weights and re-derive ratios from summed implied denominators. Network/Sankey/Heatmap are rendered from the adj-bearing type-edge table (`source,target,weight,ratio,ratio_adj`), so the metric selector embeds all three. The comparison report is re-emitted by `84`'s report-only path with the 2,000-row cap and restored tau 8/9/3 provenance.

**Counts.** FAFB: paths 11616 → 8955 (2661 clock-clock dropped), edges 2646 → 2430 (88 clock-clock, 216 off-first-layer, 0 untyped dropped); MCNS: paths 14768 → 7278 (2257 clock-clock dropped), edges 2497 → 2184 (90 clock-clock, 156 off-first-layer, 74 untyped dropped); BANC: paths 36262 → 30111 (6093 clock-clock dropped), edges 7837 → 5590 (143 clock-clock, 346 off-first-layer, 1928 untyped dropped).

**Report outcome.** applied 8/9/3; edges 8289 total / 234 common (2.8%); paths 4829 total / 24 common (0.5%).

**Provenance.** FNC path pass: DROCAT 5f3305de clean (84's path tables/visuals). First-clock report re-emit: DROCAT 17483281 clean. 17483281 changes only src/morphology.py; coana/comparison/vispath are unchanged between the heads.

**Outputs.** `data/processed/clock_network/clock_net_r7r8_to_clock_cross_firstclock_v1/` (first-clock grouped tables + adj-bearing Network/Sankey/Heatmap pages) and `data/clock-paths/reports/clock_r7r8_to_clock_cross_firstclock/` (comparison_report.html, PNGs, conserved views, the three tracked delegate Network pages — each with Synapses / Connection Ratio / Adj. Ratio — and comparison_results).

**Network inspection (2026-10-21).**
- **Conserved network**: 112 nodes / 234 common edges at threshold 3, full set; NT-coloured. The lines take the NT hex but every arrowhead stays `#646464` — a DROCAT `17483281` vispath defect, filed as `DROCAT_issue_vispath_network_arrowhead_color.md`. The fix is DROCAT `8275f0c7`; the path-level merged figure `86` verifies line/arrow equality, while this page remains a pre-fix render.
- **Per-dataset Network pages**: top **200 type edges by weight**, not the full tables (FAFB min 256 of 2,280 edges, MCNS min 300 of 2,081, BANC min 91 of 5,357). They are single colour `#008048`, so the arrow defect does not show, but the page header's "200 connections" does not state the top-N rule.
- **`81`'s four 23-node / 42-edge group networks**: single colour, arrows consistent; they are not first-clock-filtered and remain the earlier native-label view.
- **Cap decision for the data figure**: the conserved page is the only full network of this lane; the per-dataset pages need either a raised `edgeN_limit` or a stated top-N/floor rule.

**Caveat.** The first-layer filter uses settled clock labels; native intermediate labels still limit cross-dataset path conservation. The per-volume pages are type-edge networks (no clock→clock edge); the comparison report's embedded network remains DROCAT's own view, while the per-volume pages carry the adj metric.

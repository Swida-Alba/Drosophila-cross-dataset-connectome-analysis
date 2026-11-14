# 86 — path-level conserved/shared R7/R8→clock merged network  (2026-10-22)

**Question.** Which complete R7/R8→clock type paths are conserved in all three volumes, and which are shared by exactly two, when the first-clock layer drops every clock→clock connection?

**Rule.** Conserved = the exact type path appears in all three `85` first-clock path tables; shared = it appears in exactly two (FAFB+MCNS, FAFB+BANC or MCNS+BANC) and is kept. The topology is the union of the selected complete paths, so no edge-level conservation can leave a dead-end path. Conserved-only edges are solid; shared-only edges are dashed and form the `Shared (2 datasets)` edge group.

**Views.** The data figure keeps the 97 conserved paths only (solid). The shared-2 data remain in the tables but **no shared or full network page is exported** (disabled 2026-10-22; the shared-2 data are too dense). The earlier shared/full pages are archived at `archive/2026-10-22_superseded-shared-network/`.

**Metrics.** Weight, `connection_ratio` and `connection_ratio_adj` are means over the volumes that hold the edge (three for a conserved path's hops, two for a shared path's hops). The transmitter label is the canonical NT on which at least two holding volumes agree; each volume's vote is its dominant NT by summed layer weight. No consensus is grey and grouped as `No NT consensus`.

**Counts.** Conserved paths **97**, shared paths **1384** (FAFB+BANC 987, FAFB+MCNS 356, MCNS+BANC 41), conserved figure **97 paths / 63 edges / 28 nodes**; shared-2 data **1384 paths / 593 shared-only edges** (retained in the tables, not drawn); full tables **656 edges / 184 nodes** (63 conserved / 593 shared); self-loops 14. NT consensus 534 edges, no consensus 122; clock types reached: conserved figure **11/21**, full tables **18/21** (missing DN2, LNd_CRY-, s-CPDN3C).

**Outputs.** `data/clock-paths/figures/clock_r7r8_to_clock_merged_conserved_network.html` (conserved figure; shared/full network pages disabled); `data/clock-paths/tables/20_merged_conserved_{paths,edges,nodes,summary}.csv`.

**Pages.** The DROCAT arrowhead issue is closed by `8275f0c7`; the conserved page has line/arrow equality across every NT group.

**Provenance.** DROCAT `5a4ba0e2deee58745014629fcd685fffedea852d` clean; vispath renders on the reported arrowhead fix. The `85` first-clock tables are the inputs; no pathfinding or backend query was rerun.

**Caveat.** Exact type-path matching leaves 3 clock types reached only by single-volume paths (`DN2`, `LNd_CRY-`, `s-CPDN3C`), and native relay names still differ across volumes. Self-loops are same-type hops on a selected path. The figure subset is a path-level representative; the full table and full page retain every shared path.

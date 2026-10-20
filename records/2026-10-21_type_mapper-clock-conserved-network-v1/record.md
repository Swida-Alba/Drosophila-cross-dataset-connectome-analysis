# 78 — the conserved-in-3 clock network  (2026-10-21)

**Question.** What do the connections conserved in **all three** datasets look like as one type-level network, with the Network tab's three metrics?

**Method.** `11_conservation_classes.csv → class == 'conserved'` (117 directed type pairs, every dataset present); each edge's `weight`, `connection_ratio` and `connection_ratio_adj` are the means over the three datasets of that dataset's own `01_baseline_network_<ds>_type_edges.csv` row. Nodes are the 21 clock types in the family's normalized plate-page-1 fills (S 0.80× / L 1.21× the palette mean, close hues re-spaced); the edges carry the conservation page's conserved-class hue `#7f2704`.

**Figure.** `data/clock-network/figures/clock_conserved_all_datasets_network.html` — 21 nodes / 117 directed edges; the Connection Metric offers **Synapse Count / Connection Ratio / Adj. Ratio**, and the hover lists all three.

**Deliverables.** The one HTML page (5 MB class) and this record.

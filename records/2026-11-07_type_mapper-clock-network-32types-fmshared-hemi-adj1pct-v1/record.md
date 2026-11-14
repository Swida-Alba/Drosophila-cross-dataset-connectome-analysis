# 152 — FMshared hemisphere networks at the 1 % adjusted-ratio gate

**Question.** Which FAFB∧MCNS shared mirror pairs clear a pair-level adjusted-ratio >=1 % gate, and what are the ipsi and contra networks at that gate?

**Method.** `149`'s `12_fm_hemisphere_{ipsi,contra}.csv` rows (mirror-collapsed clock pairs; `ratio_adj` = mean of the FAFB and MCNS pair-level adjusted ratios) filtered at `ratio_adj >= 0.01`. BANC support = the conserved BANC mirror pair from `12_hemisphere_*_banc_v888.csv`. Colour = support class; opacity = adjusted-ratio band (1–5 % 0.3, 5–10 % 0.6, >10 % 1.0), reusing `151`'s ladder. Rendered through `149.render_network()` with `149`'s 32-type node fills and the saved 32-node layout.

**Counts.** **ipsi:** 66 edges / 32 nodes drawn (28 with a surviving edge); 44 BANC supported / 22 FAFB+MCNS only; bands 1–5 % 60 / 5–10 % 5 / >10 % 1; adj 1.02–13.25 %.

**contra:** 24 edges / 32 nodes drawn (18 with a surviving edge); 16 BANC supported / 8 FAFB+MCNS only; bands 1–5 % 23 / 5–10 % 1 / >10 % 0; adj 1.09–5.20 %.

**Outputs.** `data/clock-network-32types/FMshared/adj1pct/hemisphere/`: `clock_hemisphere_{ipsi,contra}_FMshared_adj1pct_network.html`, `tables/17_adj1pct_hemisphere_{ipsi,contra}.csv`, `manifest.json`, `README.md`.

**Caveats.** The gate is pair-level (mean adjusted ratio), not path-level (`151` uses a path's `min_ratio_adj > 1 %`). The whole 32-type universe is drawn on the saved 32-node layout, so isolated nodes remain visible; `nodes_with_edges` counts only types carrying a surviving edge. Additive: the unfiltered per-volume pages keep their 140 / 43 edges.

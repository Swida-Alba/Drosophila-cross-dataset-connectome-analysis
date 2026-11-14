# 110 — photo→clock 2 % pilot  (2026-10-25)

**Question.** What remains when the photo→clock path-level
adjusted-ratio threshold is raised from 1 % to 2 %?

**Rule.** Exact realized `min_ratio_adj > 0.02`; the filter is
applied per volume before the BANC visual bootstrap. Only
per-dataset and FAFB+MCNS shared networks are exported; no
conserved view.

**Counts.** FAFB 26,660→7,765; MCNS 22,265→5,604; BANC 6,524→968; shared FAFB+MCNS **2,321** paths.

**Outputs.** `figures/photo_to_clock_2pct_{view}_{version}_network.html`
and `tables/32_*`.

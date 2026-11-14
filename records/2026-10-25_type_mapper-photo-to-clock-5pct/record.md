# 110 — photo→clock 5pct pilot  (2026-10-25)

**Question.** What remains when the photo→clock path-level
adjusted-ratio threshold is raised from 1 % to 5 %?

**Rule.** Exact realized `min_ratio_adj > 0.05`; the filter is
applied per volume before the BANC visual bootstrap. Only
per-dataset and FAFB+MCNS shared networks are exported; no
conserved view.

**Counts.** FAFB 26,660→306; MCNS 22,265→273; BANC 6,524→86; shared FAFB+MCNS **128** paths.

**Outputs.** `figures/photo_to_clock_5pct_{view}_{version}_network.html`
and `tables/33_*`.

# 120 — split per-dataset top-3 diagnostics  (2026-10-26)

**Question.** Which modules have per-dataset type-level paths even when no
exact FAFB+MCNS shared path exists?

**Rule.** Single-volume top-3 per `(source type, target)` pair; diagnostic,
not a shared page. Dense pages (more than 100 top-3 paths or 150 distinct
edges) are split by their **clock endpoint** into one page per clock target
(input) or clock source (output); the combined hairball page is removed.
BANC direct support is recomputed for the diagnostic edges.

**Result.** 157 split diagnostic pages from 10 module/volume groups. Input: `sensory_ascending` (3 volumes). Output: `descending_DNc` and the
secretory groups. Modules with no 3 % type-level paths have no page.

| Direction | Module | Pages | Top-3 paths | Edges |
| --- | --- | ---: | ---: | ---: |
| input | sensory_ascending | 63 | 1051 | 3618 |
| output | descending_DNc | 37 | 281 | 535 |
| output | secretory_CRZ | 2 | 99 | 175 |
| output | secretory_DH31 | 2 | 86 | 158 |
| output | secretory_DH44 | 3 | 158 | 279 |
| output | secretory_DILP | 3 | 154 | 292 |
| output | secretory_DMS | 3 | 140 | 263 |
| output | secretory_Hugin | 3 | 129 | 264 |
| output | secretory_ITP | 1 | 15 | 34 |
| output | secretory_NSC_unknown | 40 | 416 | 1199 |

**Outputs.** `figures/<direction>/*_3pct_top3_diagnostic*_<clock>.html` (the
unsplit small modules keep the old stem);
`tables/<direction>/<module>/*_3pct_top3_diagnostic*_{paths,edges,nodes}.csv`;
`tables/diagnostic_summary.csv`; `tables/<direction>/diagnostic_direct_edges.csv`.

**Rerun.** `python analysis/120_module_type_diagnostics.py` (after `119`).

**Provenance.** DROCAT `495a6ac5`, clean.
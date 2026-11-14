# 2026-11-10 — `245`: pack the `5thsLNv_LNd6` validation + vispath weighted-Jaccard

**Question.** User: combine in+out (reasonable?), drop threshold 15, keep the
unstripped overall weighted Jaccard written via the vispath heatmap, and save the
validation in `data/5thsLNv_LNd6-validation/`.

**Done.** (a)+(b) live in `244`: combined in+out LLR is the headline and its sign
equals the curation at every threshold 1-10 (llr_combined.csv); THRESHOLDS no
longer includes 15. Combining is reasonable because per-direction log-evidence
adds (each scored on its own partner set, not pooled vectors) and empirically the
combined sign is threshold-invariant; caveat: directions are not strictly
independent, so combined bits are a decision statistic. (c) This script renders
the UI run's unstripped overall weighted-Jaccard 4x4
(`data/raw/profiling/profiling_MCNS_5thsLNv_LNd6_20261110_201514`) through `VisConnMatInteractive` to
`weighted_jaccard_overall_vispath_heatmap.html` and keeps the CSV. (d) The 243 and
244 deliverables are copied (digest-verified) into `similarity_matrix/` and
`full_partner_llr/` under `data/5thsLNv_LNd6-validation/`, with a top-level README.

**Gates.** weighted-Jaccard symmetric/unit-diagonal; vispath page size + metric
name; every copied file digest equals its source.

**Files.** data/5thsLNv_LNd6-validation/ (README, weighted_jaccard_overall.csv,
weighted_jaccard_overall_vispath_heatmap.html, similarity_matrix/, full_partner_llr/);
this record + provenance + manifest.

# 2026-11-10 — `243`: the `5thsLNv_LNd6` 4x4 similarity matrix, and shared partners stripped

**Question.** The user: find the MCNS `5thsLNv_LNd6` separation records/data (the
four neurons settled 12254+13531 -> `5th-LNv`, 11901+14633 -> `LNd_CRY+_ITP+`; L
by morphology, R by connectivity), plot the 4x4 connectivity similarity matrix
as the UI's Similarity > Connectivity > Comparison produces it, and write a
version with the shared partners of the L pair and of the R pair stripped,
within the MCNS.

**What was run.**
- `ConnectivityProfileComparer.run()` — query `5thsLNv_LNd6`, `male-cns:v1.0`,
  aggregation_level='bodyid', top_k=25, top_m=5,
  min_synapse_threshold=3, direction='both'. UI run:
  `data/raw/profiling/profiling_MCNS_5thsLNv_LNd6_20261110_201514` (append-only under data/raw/profiling).
- Stripped pass (user's definition): strip set per direction = (partner types
  shared by the two L neurons, 13531∩14633) ∪ (those shared by the two R
  neurons, 12254∩11901), removed from every profile. Counts: upstream L=9/R=11/union=11,
  downstream L=11/R=9/union=13,
  overall L=17/R=18/union=21.
  Ranks rebuilt with `compute_ranks`, re-scored by the UI's own
  `_compute_similarity_matrices`. A gate proves the
  `ConnectivityProfile.from_dict` reconstruction equals the UI's 15 matrices
  cell-for-cell (atol 1e-9). An earlier same-day pass used 'common to all four'
  as the strip set; the user corrected it to the L∪R definition above, and the
  prior manifests are preserved as sidecars in this folder.

**Separation (overall; within-type mean minus cross-type mean).**

| metric | unstripped | stripped | change |
|---|---:|---:|---:|
| jaccard | +0.033 | +0.250 | +0.217 |
| weighted_jaccard | +0.074 | +0.126 | +0.053 |
| cosine | +0.024 | +0.250 | +0.226 |
| rank_corr | +0.133 | +0.066 | -0.067 |
| rank_corr_union | +0.034 | +0.070 | +0.036 |

Per pair (overall cosine): the LNd cross-side pair 11901-14633 is 0.95 unstripped -> 0.61 stripped, while the 5th cross-side pair 13531-12254 is 0.97 -> 0.16. The stripped LNd match carries the separation; the 5th pair's residual is only a few partner types (strip_counts.csv), so its residual match is unstable and several cross-type cells are exactly 0. Read the aggregate separation with that per-pair asymmetry in mind.

**Decisions.** No curation, deck or table is edited; this is a read-only
similarity view. The unit is the partner type (side-agnostic, within MCNS),
which avoids the bodyId-level hemisphere confound documented in the 2026-10-27
shared-partner-validation record. After stripping, upstream residual sets are
tiny (0-1 types per neuron; 14633 keeps 0), so upstream
stripped metrics — especially rank correlations — are degenerate; the stripped
signal is read mainly from overall and downstream (strip_counts.csv).

**Grade.** DROCAT `c8374433`, dirty=True. The
matrix numbers tie to the connection cache and the (clean) scoring modules
`profile_comparator.py` / `connectivity_profiler.py`; the interactive HTML
heatmaps additionally depend on vispath (the dirty path at run time). The
derived figure/table folder is under the git-ignored
`data/profiling_and_comparison/*` prefix and must be force-added whole when
committing.

**Files.**
- `analysis/243_5thslnv_lnd6_similarity_matrix.py`
- `data/profiling_and_comparison/figures/5thslnv_lnd6_similarity_matrix/` —
  README, 15 stripped matrices, shared_partner_types.csv, strip_counts.csv,
  separation_summary.csv, similarity_matrix_{unstripped,stripped}.{png,svg}.
- `data/raw/profiling/profiling_MCNS_5thsLNv_LNd6_20261110_201514` — the UI run (15 matrices, profiles, heatmaps, report).
- this record, `provenance.json`, `run_manifest.json`.

**Next steps.** If the R-side separation needs a stronger test, the
homolog-paired bodyId contrast or a soma-anchored skeleton review of 11901 vs
14633 is the route (per the 2026-10-27 record); this matrix is the UI-lane view
the user asked for, not a new settlement.

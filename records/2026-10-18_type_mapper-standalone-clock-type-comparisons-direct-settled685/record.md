# 68 — standalone deep dives: APDN3 and the s-CPDN3 families, run directly

**Date**: 2026-10-18 21:47 → 22:26 · **Script**:
`analysis/68_standalone_clock_type_comparisons.py --stamp settled685` ·
**DROCAT**: `b2f3ef0d3ff58924edacebc7b7458c4dfaaa5c57` on `v4.5.0`,
**`drocat_dirty: false`** (clean worktree with shared caches symlinked) ·
**Grade**: **quotable** (direct backend runs; no extraction).

## Question

The 21-type cohesion census flags APDN3 and the s-CPDN3 subtypes as
low-intra-type groups. The user asked for standalone bodyId-level connectivity
and morphology comparisons for **APDN3**, **s-CPDN3A-E** and
**s-CPDN3B/C/D**, all three volumes, then for the earlier extracted
deliverable to be removed and the comparisons **run directly through the
current backends**, so the standalone folders inherit every current feature
(LabelMapper axes, partner grouping, label-level type cards, the matched-label
inter-dataset overview, both morphology methods, reports).

## Method — direct backend runs

Six runs, one connectivity and one morphology folder per group:

- **Connectivity** — `ConnectivityProfileComparer` multi-dataset mode (the
  54-style lane): query = the group labels, `label_mapping_file` = `53`'s
  21-label map as the tier-0 overlay, `group_partners_by_mapping=True`,
  bodyId level ON, all three volumes. The **profile cache is bypassed** so
  every profile is rebuilt from the connection caches under the current auto
  partner typing; the connection caches themselves are used. One folder holds
  the intra label and bodyId matrices plus the inter-dataset label overview.
- **Morphology** — `MultiDatasetMorphComparer` (the 55-style suite),
  `method="both"`: APDN3 at `aggregation_level='bodyid'`; the s-CPDN groups
  at `aggregation_level='custom'` with a group-only LabelMapper subset for
  the intra rows and `53`'s full map for the cross. One folder holds each
  volume's intra bodyId/group matrices, the six ordered cross pairs with the
  LabelMapper `morph_labeltype_matrix.csv`, the matched-label `overview.csv`
  (same label in source and target) and the per-pair
  `morph_matched_label.csv`.

The summary is computed from the direct group bodyId matrices only: *within*
= both endpoints in the label; *between* = the label against the other labels
of the group (APDN3 is a single label, so it has no between pool and its
between/delta/AUC cells are empty).

## Groups and sizes

| group | labels | MCNS | FAFB | BANC |
| --- | --- | ---: | ---: | ---: |
| APDN3 | APDN3 | 12 | 12 | 12 |
| s-CPDN3A-E | s-CPDN3A, B, C, D, E | 159 | 157 | 115 |
| s-CPDN3B/C/D | s-CPDN3B, C, D | 98 | 94 | 70 |

Connectivity axes equal the morphology axes except for BANC's zero-connection
neuron `720575941487532610` (s-CPDN3C): **114 / 69** connectivity axes for
s-CPDN3A-E / s-CPDN3B/C/D against **115 / 70** morphology axes. The neuron
has no connections, so it has no connectivity profile; morphology keeps it.

## Deliverables

`data/profiling_and_comparison/standalone_type_comparisons/` — 1,909 files,
776 MB on disk:

- `connectivity/<GROUP>/profiling_…/` — the group's label × label matrices
  (all five metrics × three directions) for the multi-label groups, its
  bodyId matrices, profiles, the inter-dataset label overview and the
  per-dataset + aggregate reports;
- `morphology/<GROUP>/morphology_comparison_…/` — the one-folder suite: intra
  `bodyid_level/` (APDN3) or `group_level/` + `bodyid_level/` (custom groups),
  both `vector_v2` and NBLAST, the six ordered cross pairs (labeltype
  matrices, matched-label tables, heatmaps) and the suite/cross reports;
- `maps/<GROUP>_LabelMapper.json` — the group-only preset for the custom
  intra rows; the cross uses `53`'s full map;
- `tables/within_between_summary.csv` — 81 rows (group × dataset ×
  connectivity `jaccard overall`, morphology `vector_v2 intra`, NBLAST intra);
- `report.html` — hub linking the six run reports and embedding the summary;
  `README.md`; `open_report_in_chrome.command` (localhost server for Chrome).

The record's manifest pins the six run folders, each run's 108 / 56 / 153 /
62 / 153 / 62 core files (**594** in total), the 81 summary rows, the label
map hash and the seven gates. The superseded direct passes are preserved
beside the final manifest as `run_manifest-settled685.json` and
`run_manifest-settled685-2.json`.

## Findings

**The direct values reproduce the 2026-10-18 generation's group submatrices.**
Primary cells are connectivity `jaccard overall` and morphology `vector_v2`;
the 21-type census's volume medians were 0.4467 / 0.4433 / 0.2464
(MCNS/FAFB/BANC) for connectivity and 0.6330 / 0.5221 / 0.6790 for
morphology.

- **APDN3** — connectivity within **0.1952 / 0.2021 / 0.1461**
  (MCNS/FAFB/BANC), below the volume median in all three; morphology
  vector_v2 **0.4751 / 0.5221 / 0.5808**, at or below the median. NBLAST
  within means are **0.2506 / −0.2873 / −0.3351** on its own signed scale.
  With one label there is no group-internal between pool, so the summary
  carries within only.
- **s-CPDN3A-E** — connectivity within ranges **0.0824–0.2354**; the lowest
  are BANC s-CPDN3E 0.0824 and s-CPDN3B 0.0875, FAFB s-CPDN3A 0.1476.
  Morphology vector_v2 ranges **0.3717–0.6103**; MCNS s-CPDN3D 0.3717 and
  BANC s-CPDN3D/E 0.4182/0.4280 are the lowest. Connectivity deltas against
  the group's other labels are positive everywhere (0.0386–0.1794), and the
  AUCs run 0.645–0.952.
- **s-CPDN3B/C/D** — connectivity within **0.0875–0.1917**, dominated by
  s-CPDN3B on all three volumes; vector_v2 **0.3717–0.6103**. Adding the
  narrower group raises the between pool's similarity (deltas 0.0277–0.1238
  against 0.0386–0.1794 for the five-label group). BANC s-CPDN3C reads
  **0.1105** on 18 members in both group runs, matching the five-label
  run's value exactly.

## Two backend defects found and corrected before publishing

Both were measured, not inferred:

1. **A small query reused legacy profile-cache rows.** The 21-type lane had
   245 bodyIds, so its batch path skipped the profile cache and rebuilt from
   the connection caches; the 12-neuron APDN3 query took the per-neuron path
   and loaded cached rows predating auto partner typing. Its BANC APDN3
   within mean was **0.1653**, and 4 typed partners appeared under a
   collective `untyped` key. Bypassing the profile cache rebuilt the same
   profile the 21-type lane used (21 upstream keys, no `untyped`, 25 mapped
   partners) and restored **0.1461**. The final runs therefore build every
   profile from the connection caches.
2. **A connectionless neuron entered the bodyId matrix on the small-batch
   path.** The >100-neuron path returns no profile for BANC's
   `720575941487532610` (s-CPDN3C), but the per-neuron path built an
   all-zero profile. The first corrected pass carried 19 s-CPDN3C axes in
   s-CPDN3B/C/D, giving BANC s-CPDN3C **0.0989** there against **0.1105** in
   s-CPDN3A-E. DROCAT `b2f3ef0d` drops a profile with no upstream and no
   downstream partners on every batch path; the final axes are 114 / 69 on
   connectivity and the label reads 0.1105 in both groups. A regression test
   (`tests/core/test_profiling_groups.py::test_connectionless_profile_is_dropped_whatever_the_batch_size`)
   pins the two paths together.

## Gates — all green (7)

`54`'s label-map gate (245/242/198, 685 unique bodyIds); each connectivity
run's type labels/anchors equal the group labels and every bodyId matrix
covers exactly that group's members (the zero-connection member absent); each
morphology suite declares the group's intra level, both methods, `53`'s map
for the cross and the group subset for the custom intra rows, and carries the
matched-label overview plus the label-level type view; every run report
exists; the summary is computed from the direct matrices only. Manual checks
beyond the script: the six run reports and the hub exist; the cross overviews
are 1 / 5 / 3 label rows for APDN3 / s-CPDN3A-E / s-CPDN3B/C/D; the BANC
axes are 12/114/69 (connectivity) and 12/115/70 (morphology); the hub's links
resolve under the localhost launcher.

## Decisions

- The direct runs **replace the extracted deliverable**; the extraction is
  archived under
  `archive/2026-10-18_superseded/extracted-standalone/` and remains the
  byte-level witness that the group submatrices equal the 21-type matrices.
- Run cores are force-added (matrices, members, parameters, READMEs, the six
  reports' label views); renders, profiles and skeletons stay on disk.
- The direct lane is the live article lane; no 21-type score is re-derived by
  the standalone folder, and `clock_similar_candidates` is untouched.

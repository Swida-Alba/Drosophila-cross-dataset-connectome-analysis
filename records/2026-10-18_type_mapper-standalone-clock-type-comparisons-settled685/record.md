# 68 — standalone deep dives: APDN3 and the s-CPDN3 families at bodyId level

**Date**: 2026-10-18 19:24 → 19:25 · **Script**: `analysis/68_standalone_clock_type_comparisons.py --stamp settled685` ·
**DROCAT**: `b4996bc80157a0ef41fa88dc1865b827cfb25b1c` on `v4.5.0`, **`drocat_dirty: false`** (clean worktree with shared caches) ·
**Grade**: **quotable** (extraction; no new scoring).

## Question

The 21-type cohesion census flags APDN3 and the s-CPDN3 subtypes as
low-intra-type groups. What do their per-neuron connectivity and morphology
comparisons look like when isolated from the 21-label matrices? The user asked
for standalone **APDN3 bodyId-level**, **s-CPDN3A-E**, and **s-CPDN3B/C/D**
comparisons.

## Method — extract, do not re-score

Every value is an exact submatrix of the 2026-10-18 generation:

- `54` custom lane `profiling_…_170625/` — the 15 connectivity
  `bodyid_similarity_{metric}_{direction}.csv` per-neuron matrices and the
  21-label `similarity_{direction}_{metric}.csv` matrices (d563b94 scores);
- the one `55` suite folder — `bodyid_similarity_{vector_v2,nblast}.csv` and
  `group_similarity_{method}.csv` per volume (d563b94 scores);
- the `58` census `similarity_per_cell_per_type.csv` (1,197 rows), filtered
  to the group labels.

The script selects the settled members by bodyId, writes the exact
submatrices, and does not touch the network, caches or scorers. BANC's
zero-connection neuron `720575941487532610` has no connectivity profile, so
it is absent from the connectivity submatrices by design; the morphology
matrices keep it.

## Groups and sizes

| group | labels | MCNS | FAFB | BANC |
| --- | --- | ---: | ---: | ---: |
| APDN3 | APDN3 | 12 | 12 | 12 |
| s-CPDN3A-E | s-CPDN3A, B, C, D, E | 159 | 157 | 115 |
| s-CPDN3B/C/D | s-CPDN3B, C, D | 98 | 94 | 70 |

The BANC connectivity matrices carry 114 / 69 axes for the last two groups
(the zero-connection member is absent); the morphology matrices carry all.

## Deliverables

`data/profiling_and_comparison/standalone_type_comparisons/` — 360 files,
37 MB:

- `tables/type_level/connectivity/<GROUP>/` — the group's label × label
  submatrix for all 15 metric × direction cells;
- `tables/type_level/morphology/<GROUP>/` — vector_v2 and NBLAST;
- `tables/bodyid/connectivity/<GROUP>/` — the group members' bodyId
  submatrix for all 15 cells (exact global cells);
- `tables/bodyid/morphology/<GROUP>/` — vector_v2 and NBLAST;
- `tables/cohesion/<GROUP>_{per_type,primary,not_cohesive}.csv` — the 58
  census filtered (57 cells × group labels);
- `figures/` — 42 static heatmaps (type-level and bodyId) and one
  within-vs-between cohesion figure per group;
- `report.html` — self-contained summary (figures embedded, primary and
  not-cohesive tables); `open_report_in_chrome.command` serves the folder on
  localhost for Chrome.

`run_manifest.json` pins the source folders/parameters, the label map and the
census hash, the group members, the 11 gates and all 360 output hashes;
`provenance.json` carries the clean head.

## Findings — the low intra-type signal, isolated

Primary cells are connectivity `jaccard overall` and morphology `vector_v2
intra`; the 21-type median within-type mean is 0.4467 / 0.4433 / 0.2464
(MCNS/FAFB/BANC) for connectivity and 0.6330 / 0.5221 / 0.6790 for
morphology.

- **APDN3** — connectivity within 0.1952 / 0.2021 / 0.1461 (MCNS/FAFB/BANC),
  below its volume's 21-type median in all three; morphology vector_v2
  0.4751 / 0.5221 / 0.5808, at or below the median. **4 not-cohesive census
  rows**: BANC `rank_corr_union downstream` (AUC) and NBLAST in all three
  volumes. The bodyId submatrices show the 12 members' within-block
  structure; the type is cohesive in the primary cells but at a low level.
- **s-CPDN3A-E** — connectivity within ranges **0.0824–0.2354**, every
  subtype below the volume median; the lowest are BANC s-CPDN3E 0.0824 and
  s-CPDN3B 0.0875, FAFB s-CPDN3A 0.1476. Morphology vector_v2 ranges
  **0.3717–0.6103**; BANC s-CPDN3D/E (0.4182/0.4280) and MCNS s-CPDN3D
  (0.3717) are the lowest. **23 not-cohesive census rows**, concentrated in
  BANC upstream/downstream connectivity for s-CPDN3B/E, NBLAST, and three
  cross-dataset morphology cells (s-CPDN3C/B/D/E).
- **s-CPDN3B/C/D** — the three-label subset is dominated by **s-CPDN3B**:
  12 not-cohesive rows, 7 of them s-CPDN3B (BANC connectivity, NBLAST,
  cross-dataset), while s-CPDN3C/D each contribute one or two; the bodyId
  submatrices show the B/C/D blocks separately.

The report's not-cohesive tables name every failing cell and statistic; the
bodyId heatmaps use the global label order with settled-label block
boundaries, so the within-block and cross-subtype pairs can be read directly.

## Gates — all green (11)

`54`'s label-map gate; the custom-lane/one-suite sources; type-level
submatrix axes = the group labels and cells = the global matrices; bodyId
submatrix axes = the group members present and cells = the global matrices
(absent connectivity members are zero-connection with no profile); the
census rows are 57 cells × group labels; every figure non-trivial; the report
is self-contained and contains every group.

## Decisions

- The standalone comparisons are **derived from the 2026-10-18 generation**,
  not new runs; the score provenance is the generation's `d563b94`, and the
  extraction ran on the clean `b4996bc` head.
- The deliverable is force-added whole (tables + figures + report + README),
  latest generation only, under the data folder it derives from.
- The bodyId matrices are the per-neuron detail; the type-level matrices are
  the group's block submatrix; the census tables are the statistical reading.

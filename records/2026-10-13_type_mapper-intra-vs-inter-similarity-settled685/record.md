# 58 — which clock types are not more similar to their own kind than to other types, tested twice per metric

**Date**: 2026-10-13 14:15 → 16:40 (four passes, final `--perm 20000`) · **Script**: `analysis/58_intra_vs_inter_type_similarity.py --stamp settled685 --perm 20000 --seed 20261013` ·
**DROCAT**: head `78ffc8e7969cf64876a323bc9d9e0c7aee48b1b3`, **`drocat_dirty: false`** · **Grade**: **quotable**.

## Question

The user's second ask after the re-run — *find the types whose intra-type similarity is not
significantly higher than the inter-type similarities* — then two follow-ups that changed the
design: **cover all metrics**, and **review whether the statistics are fitted to all metrics, given
that the metrics have distinct value ranges and distributions**.

## Method

The primitive is always the **per-neuron** matrix. A label matrix cannot carry this question: its own
diagonal is a group profile against itself, measured **1.0 on all 45** of `54`'s label cells.

Per (volume, metric × direction) matrix M, diagonal excluded, upper triangle only: `within_t` (both
endpoints labelled *t*), `between_t` (exactly one), `outside_t` (neither — published, and used as the
second comparator).

**Significance is a label permutation** (20,000 draws; one seeded stream per cell keyed by
`sha256(seed : lane : dataset : metric : direction)`, so a p never depends on iteration order). Block
sizes stay fixed and labels are re-dealt, so the null states *"the settled label carries no information
about similarity"* while type size — the main driver of a block mean's variance — does not move.
One-sided p = (1 + #{null ≥ obs})/(P+1), floor 5.0e-05 published beside every p. **Mann-Whitney is not
the test** (a type's two pair sets share neurons, so its independence assumption fails by construction);
its U is the effect size `auc_within_gt_between` and its nominal p sits in a column marked nominal.
**BH inside one declared family: the 21 types of one cell** (57 families); nothing is stacked across a
volume's 15 cells, which are 15 views of one neuron set.

## The review the user asked for, and what it changed

Measured per cell (`tables/metric_audit.csv`, 57 rows) — the metrics do **not** share a distribution:

| family | range | structure |
| --- | --- | --- |
| `jaccard`, `weighted_jaccard`, `cosine` | [0, ~1], median ≈ 0.02 | **17–68 % of pairs exactly 0**; within nonzero rate 0.96 vs between 0.58 → a **+0.38 prevalence contrast**; `jaccard` takes only ~200–670 distinct values over 30–60 k pairs |
| `rank_corr`, `rank_corr_union` | [−1, 1], **median ≈ −0.86** | mass pinned near the floor, ~500–3,700 distinct values, heavy ties; prevalence contrast ≈ 0 (−0.004 / +0.001) |
| `vector_v2`, `nblast` | [−1, 1] | `vector_v2` separates (0.80 vs 0.10 in BANC); `nblast` barely (−0.66 vs −0.37) |

The permutation test is **exact on every one of them** — it assumes nothing about shape — so validity
was never the problem. **The statistic was**: on the overlap family a mean difference is largely a
nonzero-prevalence contrast, and on the correlation family it compares means on a saturated, heavily-tied
scale where +0.2 is not the size of effect that +0.2 is in jaccard. So each type is now tested **twice on
the same permutations**:

* **`delta` = within − between** — the direct intra-vs-inter contrast, on the metric's own scale;
* **`auc_vs_whole_matrix`** — the probability that a within-*t* pair outranks a pair drawn from the whole
  matrix, from average ranks. Scale-free, comparable across metrics, immune to skew, ties and
  floor-saturation.

**Cohesive requires both at q ≤ 0.05 with `delta > 0`**, and `failed_statistic` names which one the call
turned on. Companions published per row: `z_delta_in_null_sd` (Δ in units of its own permutation null's
SD — the scale-free effect size), `within_median`/`between_median`, `prevalence_within`/`prevalence_between`.

**What the second statistic cost**: 1,144 → **1,093** of 1,197 cohesive. Of the 104 failures, **51 turn on
the rank test alone, 49 on both, and only 4 on Δ alone** — the rank test is the stricter one nearly
everywhere, which is exactly the asymmetry the review predicted.

## Coverage — 57 cells, three lanes, 1,197 tests

`connectivity` 45 (`54`'s five metrics × three directions × three volumes — the whole list at
`profile_comparator.py:11895`); `morphology` 6 (`55`'s two intra methods × three volumes, discovered
folder by folder because the methods share one name prefix); `morphology_cross` 6 (the ordered pairs, a
rectangular matrix whose null re-deals the **target** labels; no self-pair excluded — these volumes share
no numeric bodyId, measured). Not testable: `54`'s cross-dataset connectivity overview, which is
label-level by the backend's own boundary.

## Answer

**1,093 cohesive · 85 not-significant · 19 intra-not-above-inter, over 25 of the 57 cells.**

* **Connectivity 921/945**, and the 24 failures are structured, not scattered: **20 of 24 are
  `downstream` cells** (BANC 14, FAFB 5, male-CNS 1; 4 more BANC upstream). Same-type synaptic cohesion is
  mostly an *upstream* phenomenon here. BANC `DN2` stays the clearest case (four downstream cells, passes
  upstream/overall).
* **Shape: `vector_v2` 53/63, `nblast` 16/63** — male-CNS 20/21 vs 5/21, FAFB 12/21 vs 5/21, BANC 21/21 vs
  6/21. Same neurons, same labels: the NBLAST result is about the **method**.
* **FAFB `5th-LNv` is the sharpest label finding and it is shape-only**: cohesive in **all 45 connectivity
  cells** (Δ +0.18…+1.56, AUC ≥ 0.96) and intra-**below**-inter in **all three NBLAST cells and in
  FAFB's `vector_v2` cell** — FAFB 0.1506 vs 0.1686, male-CNS 0.2449 vs 0.4215, BANC −0.6608 vs −0.3733 —
  and not-significant on 3 of its 6 cross-dataset pairs. male-CNS's and BANC's `vector_v2` cells still call it cohesive (Δ ≈ +0.70), so the
  precise claim is *4 of its 6 shape cells and 3 of its 6 cross pairs*, not "every shape metric". The label
  stays (§0 is the axiom; two neurons cannot be re-typed on one pair), but no figure may call the pair
  morphologically coherent in FAFB.
* **Only `DN1pA` is cohesive in all 57 cells.** Least: `DN2` 43/57, `s-CPDN3B` 47/57, `s-CPDN3E` 48/57,
  `5th-LNv` and `DN1pB` 50/57.
* **Cross-dataset shape 103/126**: `BANC→male-CNS` perfect, `BANC→FAFB` weakest (12/21) — the same
  direction whose null bar moved between generations.
* **Comparator swap** (`tables/comparator_swap_by_cell.csv`): 79 of 104 failures still fail against the
  population baseline, while only **4 of 1,093 passes** lose significance. Failing is robust; a marginal
  pass is the comparator-sensitive claim.

## The DROCAT-side finding the fold gate caught

`within_t` reproduces DROCAT's `type_avg_bodyid_similarity_*` diagonal to **7.77e-16 on all 36**
jaccard / weighted_jaccard / cosine / rank_corr_union cells. On the nine `rank_corr` cells it does not —
up to **0.1388** apart (worst `DN1pD`; 14/21 types still equal), because
`profile_comparator.py:12707` re-scores each pair through `combined_score(a, b)` in `type_bodyids`
**list order** instead of averaging the published symmetric cell, and `rank_corr` is the only
direction-sensitive metric. The gate therefore **bounds** the backend's figure there (it must lie inside
the block's observed pair range) and records the gap. This script reads the published matrix, because
that is the primitive the deliverable ships. Not patched here (§1).

## Deliverables — one folder, inside the data it derives from

`data/profiling_and_comparison/similarity_statistics/` holds the README, `tables/` (six CSVs) and
`figures/` (four PNG+SVG + `figure_manifest.json`) in **one self-contained folder**, so the numbers, the
pictures and the method note travel together. Two instructions shaped this across the day: "store the
statistics standalone" (they were split across `data/similarity_intra_vs_inter/` and
`figures/type_mapper-clock_cohesion-all685/`, now both gone) and then "all data should store in the folder
— keep latest only" (`data/profiling_and_comparison/`), which moved the whole deliverable inside the data
prefix it is computed from and made it a rule of the repo: **AGENTS.md §3 now says derived data lives in
the folder of the data it derives from, as one subfolder, newest generation only**. The prefix is
git-ignored, so the subfolder is force-added whole (16 files, 2,876,030 B = 2.8 MB) under §3's small-table exception.
Only the latest generation is kept: the same-day passes' manifests live under
`archive/2026-10-13_superseded/141553/records/2026-10-13_intra-vs-inter-passes/` and
`…/2026-10-13_cohesion-figure-passes/` rather than piling up beside this record.

**A fifth pass at 19:39, run to make the manifest name what is on disk — and it came back a
determinism witness.** The published pass had written the failure table as
`types_not_significantly_cohesive.csv`; the deliverable ships `not_cohesive_types.csv`, so the 16:58
manifest keyed a file that no longer existed (its recorded bytes matched the renamed file exactly — a
key lag, not a data change). Re-running `58` with the same flags reproduced **all six tables
byte-identical** — same census: 57 cells × 21 = 1,197 rows, 1,093 cohesive / 85 not-significant / 19
intra-not-above-inter — which is the seeded-permutation check the census needs, and it is why `59`'s
figures were not redrawn: its `figure_manifest.json` input digest
(`55584f8e…`) still equals the live table's. The 16:58 manifest moved to the sidecar folder as
`statistics_manifest-settled685-5.json`.

**Tracked-ness, corrected: 16 files, not 17.** The whole-folder `git add -f` had also picked up a
macOS `.DS_Store`; it is out of the index again and `.gitignore` already ignores it, so every count
in `docs/` now reads 16.

Gates green (thirteen): label-map re-pivot; folder discovery printed with candidate counts and the
connectivity folder chosen by **content** (the tier-0 folder named and skipped); symmetry ≤ 1e-12 with
identical row/column axes and the diagonal excluded; every axis a settled member and every member an axis
except the disclosed profile-less BANC neuron; no type below two axes; the three pair classes partitioning
N(N−1)/2 with `outside == (N−n)(N−n−1)/2`; vectorised sums reproduced by a direct gather in every cell of
every lane; the fold cross-check; BH families of exactly 21 for **both** statistics; per-type axis counts
summing to the matrix size.

## Decisions

- **A cohesion claim now names its statistic.** A type is not "significant" — it is cohesive on both, or
  it failed on `delta` or on `auc`, and `figures/` draws those as different marks.
- NBLAST stays a coverage result and a caution, not a rival verdict; the article's shape reading stays on
  `vector_v2`, the only method defined cross-dataset.
- Downstream-only connectivity failures are recorded as a reading, not a defect claim about BANC (n = 3).

## Next steps

- **Separation, not cohesion**: is a type closer to its own members than to its *single nearest other
  type*? `s-CPDN3B`/`s-CPDN3E` and `DN2` are the candidates now. Needs a 21 × 20 pairwise design with its
  own family declaration — a new script, not a flag on this one.
- If the article wants the `downstream` asymmetry as a claim, it needs its own test (the 20-of-24 pattern
  is descriptive here, not tested).

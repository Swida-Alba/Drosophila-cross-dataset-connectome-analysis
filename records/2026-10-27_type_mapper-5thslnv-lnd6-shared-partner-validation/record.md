# 2026-10-27 — `140`: the R-side `5thsLNv_LNd6` split on shared partner types

**Question.** The user, 2026-10-27: male-CNS's `5thsLNv_LNd6` has been assigned to
`5th-LNv` and `LNd_CRY+_ITP+`. The two L bodyIds are morphologically distinct by
visual review, but the two R bodyIds are not; the R pair was placed by
cross-hemisphere connectivity similarity, whose margins are subtle. Can the R
assignment be validated by filtering to the connected partners the two types
share and focusing on the partners where the two types differ?

**Short answer.** Yes, with a direction split. On **outputs**, both R neurons
match their assigned L anchor on the common L-shared partner-type space, and the
curated 2+2 partition beats both alternatives at every threshold tested. On **inputs**,
12254 still matches 13531 strongly, but 11901 is a near tie with 13531 and flips
sign across thresholds: the LNd assignment of 11901 rests on its output
connectivity, not on a stable input preference. Nothing contradicts the
settlement, so the assignment stands unchanged.

## The records and separation evidence that already exist

| record / file | what it holds |
| --- | --- |
| [`user_data/mcns_double_claimed_assignments.csv`](../../user_data/mcns_double_claimed_assignments.csv) (row 21 of [`user_data/README.md`](../../user_data/README.md)) | the hand assignment: `12254`+`13531` → `5th-LNv`, `11901`+`14633` → `LNd_CRY+_ITP+`; `evidence_kind = pairing`, `evidence_run = profiling_MCNS_5thsLNv_LNd6_20260924_170711`. |
| [`records/2026-10-03_type_mapper-double-claim-column/record.md`](../2026-10-03_type_mapper-double-claim-column/record.md), lines 120-123 | the pairing test: `03.score_assignment_from_evidence()` enumerates all three 2+2 partitions; the curated one wins on jaccard, weighted jaccard and cosine (1.3867 / 1.4436 / 1.9202 against 1.3205–1.8878), `curated_is_best: true`. It also records that the letters come from the curation, not from the mapper. |
| [`data/raw/profiling/profiling_MCNS_5thsLNv_LNd6_20260924_170711/`](../../data/raw/profiling/profiling_MCNS_5thsLNv_LNd6_20260924_170711/) | the original 4×4 pairing run: `type_level/results/type_similarity_{cosine,jaccard,weighted_jaccard,rank_corr,rank_corr_union}_{overall,upstream,downstream}.csv`, plus one profile per neuron. The overall cosine pairs are 12254–13531 **0.9713** and 11901–14633 **0.9488**, against 12254–14633 0.9228 and 11901–13531 0.9330. Jaccard: 0.6667 and 0.7200. Weighted jaccard: 0.7421 and 0.7015. |
| [`records/2026-10-08_type_mapper-5thslnv-lnd6-double-claim/record.md`](../2026-10-08_type_mapper-5thslnv-lnd6-double-claim/record.md), lines 23-28 and 75-77 | the four-neuron table and the reading rule: the mapper names both letters for all four, the **claim** partitions 2+2, and the settlement is the curation's from the cited profiling run, not a mapper verdict. |
| [`records/2026-10-08_type_mapper-validation-expansion-pages-20261008_210400/record.md`](../2026-10-08_type_mapper-validation-expansion-pages-20261008_210400/record.md), lines 36-42 | deck pages 7-8: page 7 one panel per claiming letter, page 8 one portrait per neuron. This is the visual morphology page behind the L/R premise. |
| [`records/2026-10-02_native-clock-annotation-tables/record.md`](../2026-10-02_native-clock-annotation-tables/record.md), lines 36-39 | the native clock table and the 2/2 split: `5thsLNv_LNd6` carries 4, `fafb_clock_type` splits `12254`+`13531` → `5th-LNv`, `11901`+`14633` → `LNd_CRY+_ITP+`, reached independently of the curation. |
| [`records/2026-10-02_flylight-adopt-ss36428-20261002_222902/record.md`](../2026-10-02_flylight-adopt-ss36428-20261002_222902/record.md), lines 44-49 | the FlyLight SS36428 LM reference: the LM anatomy behind the name splits 2 → `5th-LNv` / 2 → `LNd_CRY+_ITP+`; it maps to no bodyId, so it supports the question's shape, not a per-neuron assignment. |
| [`records/2026-10-09_type_mapper-5thslnv-smp227-merged-settlement-only/record.md`](../2026-10-09_type_mapper-5thslnv-smp227-merged-settlement-only/record.md) and the 2026-10-10 successor | the merged settlement-only figure: 22 edges / 19 nodes, four `5thsLNv_LNd6` neurons, claims 204; the settlement-only pass confirmed the data gates unchanged. |
| [`data/clock_validated_31types/MCNS_validated_245_31types.csv`](../../data/clock_validated_31types/MCNS_validated_245_31types.csv) and [`data/clock_validated_expanded/MCNS_validated_245.csv`](../../data/clock_validated_expanded/MCNS_validated_245.csv) | the current published labels: 12254/13531 `5th-LNv`, 11901/14633 `LNd_CRY+_ITP+`; `fafb_mapped_type` carries both letters on all four. |

**What the original evidence's margins actually are.** The curated partition wins,
but not by much: jaccard +0.0662 over the best alternative, weighted jaccard
+0.1268, cosine +0.0324. That is the "subtle" the user describes, and it is why a
second, filtered reading is worth doing. The original run used partner **types**
(top-25 partner bodyIds, ≥3 synapses) and pooled each neuron's whole profile; the
new pass keeps the type level but removes the top-k truncation and restricts the
comparison to the shared, differential partner types.

## Method

- **Unit: partner type, not partner bodyId.** The four neurons are two L + two R.
  Each side's partners are overwhelmingly same-side (all output edges at ≥3:
  13531 85 L / 37 R; 12254 84 R / 48 L; inputs: 13531 50 L / 13 R; 12254
  54 R / 18 L). A bodyId-shared set is therefore a left-side set an R neuron is
  not expected to innervate. Partner types are the side-agnostic equivalent and
  the level the original pairing used.
- **Primary threshold ≥3 synapses** (the evidence run's floor; the article's MCNS
  floor). Sensitivity 1–15.
- **Directions:** `out` = neuron → partner, `in` = partner → neuron. They are
  reported separately; pooling them would mix two different partner sets.
- **L-shared filter:** partner types both L anchors (13531, 14633) connect to.
  The R neurons never define the filter. At ≥3: **39 output / 24 input** shared
  types. The wider group-shared set (≥1 member of each assigned group) is
  **58 / 31**, of which **19 / 7** are group-only (reachable through an R neuron
  but not through both L anchors); those are descriptive, not part of the test.
- **Differential ranking:** `|share(13531) − share(14633)|`, where a share is the
  neuron's weight on a type divided by its weight over the L-shared set. The top
  ten per direction are the focused set. This keeps a neuron's total connection
  strength from deciding the ranking.
- **Non-circular validation:** the L anchors are the only prototypes. For each R
  neuron the pass reports cosine, Spearman and Pearson on (a) the pair's own
  shared types, (b) the L-shared set, (c) the common-to-all-four types, (d) the
  top-ten differential types. It then scores all three 2+2 partitions under the
  same filter and jackknifes the common-to-all-four score by leaving one type out
  at a time.
- **Verdict rule, fixed before the numbers:** an R neuron is `supported` when its
  assigned-anchor cosine exceeds the other anchor's by ≥0.01 on the L-shared set,
  `weak` when the margin is in [0, 0.01), `contradicted` when it is negative. A
  direction is `supported` only when both R neurons are supported and the curated
  partition beats the best alternative by ≥0.05; otherwise it is `weak` unless an
  R neuron is contradicted.
- **Data:** DROCAT's canonical male-CNS cache
  (`cache/male-cns_v1_0/connections.parquet`, 25.8 M rows; the rows read here are
  dated 2026-08-18) and the MCNS neuron table for partner types. BodyIds as
  strings throughout. Untyped partners are dropped: 3 output rows / 11 synapses
  and 2 input rows / 6 synapses at ≥3 (14 and 8 partner bodyIds at ≥1); the
  typed/untyped partition is gated.
- **Not used as evidence:** the tracked vector_v2/NBLAST matrices. Both cluster
  by hemisphere rather than by type: vector_v2 gives the L pair (13531–14633)
  0.9110 and the R pair (12254–11901) 0.5461, while the same-type cross-side
  pairs are 0.7671/0.6826; NBLAST gives the L pair 0.8789, the R pair 0.8615, and
  the same-type cross-side pairs 0.2449/0.3135. **This does not merely fail to
  support the L/R premise: vector_v2 scores the L pair as the more similar pair
  (0.911 vs 0.546), the opposite of "L distinct, R ambiguous", and NBLAST scores
  both same-side pairs similarly.** Neither can grade a type split at the cell
  level, and per the project's morphology rule, a cell-level verdict needs a
  soma-anchored skeleton review, not a similarity score. The visual review in
  deck page 8 remains the morphology basis; this record grades connectivity and
  flags the metric conflict rather than letting a metric override the review.

## Results

### Primary, ≥3 synapses

| direction | R neuron | assigned anchor | cosine assigned | cosine other | margin | top-10 Δ cosine | status |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| out | 12254 | 13531 | 0.9590 | 0.9364 | **+0.0227** | +0.0153 | supported |
| out | 11901 | 14633 | 0.9489 | 0.8914 | **+0.0576** | +0.0642 | supported |
| in | 12254 | 13531 | 0.9825 | 0.9317 | **+0.0508** | +0.0475 | supported |
| in | 11901 | 14633 | 0.9697 | 0.9675 | **+0.0022** | +0.0050 | weak |

`cosine assigned/other` is on the common L-shared space; the pair-specific
cosines are 0.9609 (12254–13531) and 0.9477 (11901–14633) on outputs, and
0.9829 / 0.9697 on inputs, but each pair uses its own type set and is not the
verdict.

- **Outputs: supported.** Both R neurons are on their assigned side, and the
  curated partition wins the common-to-all-four test at every threshold tested,
  margin **+0.0756 to +0.1615** (at ≥3: +0.0769; jackknife **25/25**, minimum
  margin +0.0405).
- **Inputs: weak.** 12254 is strongly 13531-like, but 11901's margin is −0.0001
  at ≥1, +0.0021 at ≥2, +0.0022 at ≥3, then −0.0015 to −0.0065 at ≥4–≥10, and
  +0.0023 at ≥15. The curated partition still wins every threshold tested, but
  only by **+0.0114 to +0.0214** (at ≥3: +0.0214; jackknife 22/22 but minimum
  margin +0.0004). The input side does not independently validate 11901.
- **Per-type heterogeneity is real.** On the ten differential types, the non-zero
  R cell is nearer its assigned anchor's raw weight on 4/10 (12254, outputs),
  7/10 (11901, outputs), 9/10 (12254, inputs) and 6/10 (11901, inputs). Several
  types pull the other way. The verdict is the magnitude-weighted cosine, not a
  per-type majority; the top-10 cosine margin is the focused summary.
- **Differential polarity agrees on direction, weakly on 11901's input side.** On
  the L-shared types, the correlation between an R neuron's share deviation from
  the L midpoint and the L-anchor difference is **+0.225** (12254/outputs),
  **−0.401** (11901/outputs), **+0.693** (12254/inputs) and **−0.088**
  (11901/inputs); weighted sign agreement is 0.446 / 0.268 / 0.845 / 0.398. The
  signs are the assigned directions for both R neurons; the input 11901 value is
  near zero, the same tie the cosine reports. The per-type sign counts are
  heterogeneous, so the weighted metrics and the cosine, not a bare majority,
  decide.
- **The focused set agrees with the full set where it matters.** For the
  differential types, 12254's output margin is +0.0153 (weak but positive) and
  11901's is +0.0642 (strong); on inputs, 12254 +0.0475 and 11901 +0.0050. The
  asymmetry is the same one the full L-shared set reports.

### What the differential types are

- **Outputs, 5th-high (top-10 members):** LNd_b (93/65), MeVC20 (72/48), SMP168
  (23/4), CB4091 (38/22). **Outputs, LNd-high:** SMP219 (38/86), SMP368 (38/79),
  SMP223 (30/63), SMP162 (51/81), SMP220 (26/52), SMP222 (30/50).
- **Inputs, 5th-high (top-10 members):** aMe12 (171/113), DN1pA (328/289), aMe2
  (156/119), aMe1 (50/17), aMe22 (115/93). **Inputs, LNd-high:** aMe8 (165/235),
  MeVP14 (62/120), MeVPLo2 (11/36), SMP229 (3/25), SLP460 (22/44).
- The R neurons follow the anchors on many of these, but not all: e.g. 11901 is
  LNd-like on SMP368 (107 vs 79) and SMP219 (63 vs 86), while 12254 is 5th-like
  on LNd_b (78 vs 93) and SMP162 (39 vs 51); on inputs 11901 is 5th-like on aMe2
  (198 vs 119) but LNd-like on DN1pA (266 vs 289). This is why a per-type count
  is not the test.

### The bodyId-level diagnostic (why it is not the verdict)

The L-shared bodyId set is **76 output / 51 input** partner neurons, of which
**52 L / 24 R** and **42 L / 9 R** are left/right. The bodyId-level cosines are
therefore confounded: on outputs both R neurons look closer to 14633
(12254 0.615/0.745; 11901 0.569/0.753), and on inputs both look closer to 13531
(12254 0.442/0.354; 11901 0.445/0.369). That is a hemisphere effect, not a type
signal; it is the reason the test is at partner-type level. The table is
`bodyid_level_diagnostic.csv`, labelled as diagnostic only.

## Decisions

- **The assignment stands unchanged:** 12254 + 13531 → `5th-LNv`, 11901 + 14633
  → `LNd_CRY+_ITP+`. No table, deck page or curation file is edited by this pass.
- **The evidence is asymmetric and is reported that way.** 12254 is supported in
  both directions; 11901 is supported on outputs and only weak/neutral on inputs.
  The LNd placement of 11901 therefore rests on its output connectivity; the input
  side neither supports nor contradicts it.
- **Partner types are the like-for-like unit.** A bodyId-shared filter is
  hemisphere-bound; the type level is the level the original assignment used and
  the only fair cross-hemisphere comparison available in this dataset.
- **The morphology metric is not used as a judge.** The tracked vector_v2/NBLAST
  matrices cluster by hemisphere and conflict with the visual read; the record
  states this rather than letting a metric overwrite the user's review.

## Caveats

- Primary threshold ≥3; the input-side 11901 tie is threshold-sensitive and
  flips sign between ≥3 and ≥4–≥10. The output-side assignment is stable at every
  threshold tested.
- This reads the full cache, not the original profile's top-25 bodyIds; the
  values are not identical to the 2026-09-24 run, but the neuron matching is the
  same and the partner set is complete. The original run's threshold and dataset
  (male-cns:v1.0, ≥3) are reproduced.
- The partner types are the native MCNS `type` column; untyped partners are
  dropped (3 + 2 rows at ≥3). No autapses are present among the four at any
  weight, so the sums are not self-inflated.
- The L-shared filter is defined by the two L anchors, which are themselves the
  morphological premise. If that premise is wrong, the prototypes are wrong; this
  pass tests the R placement conditional on the L anchors, not the L anchors
  themselves.
- The 11901 input side is genuinely neutral at this grain. A stronger input-side
  test would need homologous partner bodyIds (L partner ↔ R partner of the same
  type) or a targeted skeleton review; this pass does not provide it.

## Grade

**Quotable on clean DROCAT `323572bf` (`drocat_dirty: false`)** for the cache
read: the script imports no DROCAT pipeline module (only this repo's
`drocat_backend`), and the connection cache rows are dated 2026-08-18 under
dataset `male-cns:v1.0`. The live manifest is `run_manifest.json`; the
prior-manifest sidecars (`run_manifest-20261027_195630.json` and later) are the
same analysis before presentation fixes. The verdict numbers did not change. The
`195857` pass corrected the descriptive group-shared count to the whole-type-set
reading (58/31, not the L-shared subset's 39/24); the final passes only made the
figures fully vector (pcolormesh cells and a stepped colour bar) and clarified
the README. The output folder is under the git-ignored
`data/profiling_and_comparison/*` prefix and must be force-added whole when
committing.

## Next steps

- If the user wants an input-side confirmation for 11901, run the
  homolog-paired bodyId contrast (L partner ↔ R partner of the same type) or a
  soma-anchored skeleton review of 11901 vs 14633; do not re-open the settlement
  on the current evidence.
- No re-render of the deck or the 31-type tables is needed: the settled labels
  did not move.

## Files

- `analysis/140_5thslnv_lnd6_shared_partner_validation.py` — this pass.
- `data/profiling_and_comparison/figures/5thslnv_lnd6_shared_partner_validation/`
  — `README.md`, `shared_partner_types.csv`, `differential_partner_types.csv`,
  `pairwise_similarity.csv`, `partition_scores.csv`, `assignment_verdict.csv`,
  `differential_polarity.csv`, `threshold_sensitivity.csv`,
  `bodyid_level_diagnostic.csv`, `shared_partner_contrast.{png,svg}`,
  `assignment_margin.{png,svg}`.
- `records/2026-10-27_type_mapper-5thslnv-lnd6-shared-partner-validation/` —
  this record, `provenance.json`, `run_manifest.json`, and the prior-manifest
  sidecars.

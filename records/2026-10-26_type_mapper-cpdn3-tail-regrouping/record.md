# 2026-10-26 — s-CPDN3 20% partner-count tail removal and regrouping

## Question

If the lowest 20% of s-CPDN3 neurons by partner count are removed, how much does the
constrained within-subtype regrouping improve?

## Definition

The tail score is **total profile partner types** (`n_upstream_types + n_downstream_types`)
from the rare-partner table, ranked separately per dataset. Exactly `round(0.20 * n)` neurons
are removed, with ties at the cutoff broken by **bodyId ascending**. The per-dataset cutoffs:

| dataset | n | removed | cutoff (types) | at cutoff | removed at cutoff |
|---|---:|---:|---:|---:|---:|
| MCNS | 159 | 32 (20.1%) | 29 | 8 | 2 |
| FAFB | 157 | 31 (19.7%) | 22 | 6 | 2 |
| BANC | 114 | 23 (20.2%) | 10 | 3 | 2 |

Sensitivities: rank by the weaker direction (minimum upstream/downstream partner types) and by
the full-cache raw bodyId partner count (upstream + downstream raw partners). These change which
neurons are removed; the primary total-types result is the headline.

## Method

The survivors are re-clustered through the same machinery as `101`: for each broad subtype, a
consensus of spectral, average, complete and Ward partitions on the method affinity, then a local
search on that affinity; the A–E multiple-choice DP maximises the **Jaccard** size-weighted mean
`Σ_g n_g μ_g / Σ_g n_g`. Jaccard, rank-union and vector_v2 remain separate clustering inputs.

Comparisons:

- **k=26** — the native subtype count used by `101` (headline);
- **k=30** — the maximum k;
- **k=21** — same average neurons/group as full-set k=26: 21 groups over the survivors ≈ 6.0
  neurons/group, versus 26 groups over the full cohort ≈ 6.1. This isolates the group-size
  effect from the composition effect.

## Results — fixed k

Jaccard clustering, total-types tail, k=26:

| dataset | full | tail | delta | relative | floor full → tail |
|---|---:|---:|---:|---:|---:|
| MCNS | .3728 | .3850 | **+.0122** | +3.3% | 25/26 → 25/26 |
| FAFB | .3560 | .3806 | **+.0247** | +6.9% | 22/26 → 25/26 |
| BANC | .1957 | .2265 | **+.0308** | +15.7% | 20/26 → 23/26 |

At k=30 the Jaccard deltas are +.0124 (MCNS), +.0221 (FAFB) and +.0312 (BANC); MCNS floor
coverage slips 29/30 → 28/30, FAFB 28/30 → 30/30, BANC 22/30 → 26/30.

All clustering inputs at k=26 (delta, relative):

| method | MCNS | FAFB | BANC |
|---|---:|---:|---:|
| jaccard | +.0122 (+3.3%) | +.0247 (+6.9%) | +.0308 (+15.7%) |
| rank_union | +.0149 (+4.0%) | +.0237 (+6.7%) | +.0298 (+16.0%) |
| vector_v2 | +.0054 (+1.9%) | +.0051 (+1.9%) | +.0194 (+15.0%) |

## Results — same neurons/group

At fixed k=26 the survivors form smaller groups (4.9 / 4.8 / 3.5 neurons/group), which can raise
per-group Jaccard mechanically. Comparing full k=26 with tail k=21 (~6.0 neurons/group) gives:

| dataset | full k=26 | tail k=21 | delta | relative |
|---|---:|---:|---:|---:|
| MCNS | .3728 | .3592 | **−.0136** | −3.7% |
| FAFB | .3560 | .3558 | **−.0002** | −0.1% |
| BANC | .1957 | .2136 | **+.0179** | +9.2% |

So the fixed-k gain is mostly a **group-size effect** in MCNS and FAFB: after matching
neurons/group the mean is flat (FAFB) or lower (MCNS). BANC keeps a positive same-size gain
(+0.0179, +9.2%). The fixed-k floor improvements in FAFB and BANC are real at that group size,
but they are not evidence of a better partition at constant neurons/group.

## Tail-definition sensitivity (k=26 delta, Jaccard)

| scenario | MCNS | FAFB | BANC |
|---|---:|---:|---:|
| total profile types (primary) | +.0122 | +.0247 | +.0308 |
| weaker-direction types | +.0090 | +.0293 | +.0253 |
| total raw bodyIds | +.0165 | +.0288 | +.0322 |

The weaker-direction tail is the least consistent: vector_v2 in MCNS is −.0004 at k=26. The
raw-bodyId tail behaves like the total-types tail, with a larger MCNS gain.

## Answers

- **At the fixed headline k=26**, removing the total-partner-count tail improves the
  size-weighted Jaccard by **+0.012 (MCNS), +0.025 (FAFB), +0.031 (BANC)**; FAFB and BANC also
  gain floor coverage.
- **At the same average neurons/group**, only **BANC** improves (+0.018); MCNS is 0.014 lower
  and FAFB is flat. The MCNS/FAFB fixed-k gains are largely because the surviving groups are
  smaller.
- The improvement is smaller for vector_v2 and depends on the tail definition; the
  weaker-direction tail can be flat.

## Figure

`tail_removal_curve.png/.svg` — one axis per dataset, k=5–30, the three clustering inputs
overlaid. Solid lines are the 20%-trimmed cohorts; dashed lines are the full-set curves in the
same method colours; the black dotted horizontal line is the DN2 floor and the light green area
is above it. The gray band is the 14-type non-DN3 mean ± 1 SD (MCNS .499±.123, FAFB .478±.118,
BANC .351±.143). Whiskers are a 95% percentile bootstrap over the k selected groups (2000
resamples); this is a descriptive interval for group heterogeneity, not a cohort-resampling CI.
The curve is the fixed-k view and carries the same-neurons/group caveat: the trimmed groups are
smaller at the same k, so the separation from the dashed full-set curves is not a pure
partition-quality gain.

## Outputs

`data/profiling_and_comparison/figures/s_cpdn3_tail_regrouping/`:

- `tail_removal_sensitivity.csv` — all 3 scenarios × 3 datasets × 3 methods × k=21/26/30,
  with full/tail means, deltas, floor coverage, min group, group sizes and allocations.
- `tail_removal_curves.csv` — the same metrics for every k=5..30, including the group-bootstrap
  95% CI columns.
- `tail_removal_curve.png/.svg` — one axis per dataset, trimmed solid vs full-set dashed, with
  the non-DN3 band and group CIs.
- `tail_removal_counts.csv` — removed n, cutoff and tie counts.
- `README.md` — headline, curve, same-size check, sensitivities, caveats.

Earlier passes are preserved as `run_manifest-20261026_015044.json` (same-size check) and
`run_manifest-20261026_020341.json` (k=5–30 curve). This pass adds the non-DN3 band and
group-bootstrap CIs and does not change the bodyId counts.

## Gates — all green

- Exactly round(20%) of each dataset's s-CPDN3 neurons are removed.
- All five broad subtypes retain at least two neurons.
- The full-set rerun reproduces `101`'s allocation at k=5..30 within 1e-9.
- Every tail allocation sums to k with groups of at least two neurons.
- The reported delta equals tail minus full.
- The curve covers k=5..30 for every scenario/dataset/method.
- Every tail mean lies inside its group-bootstrap 95% CI.
- The curve PNG is above 50 KB and the SVG above 10 KB.

## Caveats

- The tail is **neuron-level partner-count richness**, not a trim of each neuron's rare
  partners. Trimming partner lists would require recomputed similarity matrices and is a
  different experiment.
- The cutoff ties are split by bodyId; the cutoff and tie counts are published so the arbitrary
  part is visible.
- At fixed k, removing 20% of neurons shrinks groups; the k=21 check controls the average size,
  but the partition composition still changes.
- Full-set first pass, no hemisphere-balanced resampling. The result is a cohort sensitivity,
  not a claim that the removed neurons are biologically invalid.

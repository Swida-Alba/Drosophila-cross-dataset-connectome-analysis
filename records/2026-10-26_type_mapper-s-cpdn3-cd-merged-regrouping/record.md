# 2026-10-26 — s-CPDN3 A/B/C+D/E regrouping

## Question

Rerun the final s-CPDN3 regrouping with **s-CPDN3C and s-CPDN3D merged into one class**,
then split A, B, C+D and E into 3–5 connectivity subtypes each, keeping the 15% connectivity
tail and the four-neuron minimum.

## Why merge C and D

The referenced MCNS DN3-assignment review found that C/D cannot be separated reliably from
morphology: the FAFB C/D fine types overlap heavily, vector-v2 clustering reaches only ARI .456,
and skeleton-shape clustering is near chance. The MCNS `SMP227` and `CB4091` C/D labels are also
ambiguous. C+D is therefore the defensible working class; the fine C/D native types remain in
`native_type_audit.csv` via `source_broad_counts`.

## Method

- C and D are merged **before** every step; A, B, C+D and E are the four classes.
- Tail: lowest **15%** of each class by mean Jaccard to the other neurons of that class; ties by
  bodyId. Removed: MCNS 24 (A6/B3/C+D11/E4), FAFB 24 (A6/B4/C+D10/E4), BANC 17 (A5/B2/C+D8/E2).
- Candidates: within each class, k=3,4,5; consensus of spectral, average, complete and Ward on
  the Jaccard affinity; repair every group to at least four neurons; local search maximizing the
  size-weighted Jaccard.
- Selection: enumerate all 3^4 allocations; require ≥4 neurons per group. Because merging C+D
  makes 95% floor coverage unreachable in all datasets, choose the allocation with the maximum
  size-weighted Jaccard and break allocations within 0.001 of the maximum by higher floor
  coverage.
- Checks: native-type audit, no-tail 4-class allocation, 10%/20% tails, partner-count tail,
  rank-union/vector-v2 candidate affinities, ten spectral seeds.

## Final scheme

| dataset | removed/retained | k | k_A/k_B/k_C+D/k_E | size-weighted | mean group | min group | floor | native ARI | native purity | min size | seed ARI |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| MCNS | 24/135 | 19 | 5/4/5/5 | **.3418** | .3620 | .2245 | 15/19 | .520 | .785 | 4 | 1.000 |
| FAFB | 24/133 | 18 | 5/4/5/4 | **.3406** | .3468 | .2461 | 17/18 | .407 | .684 | 4 | 1.000 |
| BANC | 17/97 | 16 | 5/3/5/3 | **.1960** | .1884 | .0776 | 13/16 | .217 | .619 | 4 | 0.990 |

The C+D class carries the loss: its five groups are large and heterogeneous
(MCNS sizes 18/17/10/10/9; only two of five above the MCNS floor). A/B/E remain similar to the
5-class solution.

## Cost of merging C+D

| dataset | 5-class final | C+D final | delta |
|---|---:|---:|---:|
| MCNS | .3776 | .3418 | **−.0358** |
| FAFB | .3746 | .3406 | **−.0340** |
| BANC | .1980 | .1960 | **−.0020** |

BANC is essentially unchanged; MCNS and FAFB lose about 3.5 points because C/D separation
carried real connectivity information. The 5-class 100/101 rows are references with 26/30
groups and 7–8 C and D subtypes; they are **not** constrained to 3–5 C+D subtypes and are not
direct competitors.

Within the 4-class constraint, the tail improves the no-tail same-allocation partition:
.3189→.3418 (MCNS), .3074→.3406 (FAFB), .1663→.1960 (BANC). It raises FAFB/BANC floor coverage
(.667→.944, .688→.812); MCNS coverage falls .842→.789.

## Native types and comparison rows

| dataset | native types | native size-weighted J | 5-class 100 | 5-class 101 k=26 | full 4-class, same k | final C+D |
|---|---:|---:|---:|---:|---:|---:|
| MCNS | 20 | .3281 | .3627 | .3728 | .3189 | **.3418** |
| FAFB | 26 | .3350 | .3497 | .3560 | .3074 | **.3406** |
| BANC | 22 (18 scored) | .1372 | .1682 | .1957 | .1663 | **.1960** |

Native types are morphology labels. FAFB has 26 fine CB/SMP types (4/5/7/8/2 across
A/B/C/D/E); MCNS and BANC have native types crossing class boundaries (for example BANC CB1791
A/C+D and CB2989 A/E). The final C+D partition merges native types, so native ARI is
.520/.407/.217—descriptive agreement, not a target.

## Tail and stability

The 15% tail drops 24/24/17 neurons; per-class counts are in the README. Ten spectral seeds
reproduce the final labels with ARI 1.000 (MCNS/FAFB) and 0.990 (BANC).

## Outputs

`data/profiling_and_comparison/figures/s_cpdn3_regrouping_cd_merged/`:

- `native_type_audit.csv` — native types, merged broad counts and original C/D source split.
- `regrouping_members.csv` — one row per retained neuron and subtype.
- `regrouping_groups.csv` — per subtype mean/min/max, floor and native composition.
- `regrouping_by_broad.csv` — per A/B/C+D/E sizes, means and seed stability.
- `regrouping_overall.csv` — per dataset final metrics.
- `removed_tail.csv` — the dropped 15% with scores.
- `approach_comparison.csv` — 5-class references, 4-class no-tail, tails and affinities.
- `regrouping_comparison.png/.svg` — final vs references.
- `README.md` — full report.

Earlier passes are preserved as `run_manifest-20261026_144937.json` (95%-coverage fallback,
MCNS k=18) and `run_manifest-20261026_145105.json` (max-Jaccard near-tie rule, MCNS k=19).
The final scheme uses the latter; the sidecars document the selection-rule change.

## Gates — all green

- Retained + removed equals the s-CPDN3 population; no overlap.
- Every final subtype has at least four neurons; each of A/B/C+D/E has 3–5 subtypes.
- The 5-class reference and native-type rows cover their full populations.
- Ten spectral seeds reproduce the labels (ARI ≥ .99; BANC .990).
- The comparison figure is above 50 KB.

## Caveats

- The final C+D scheme is deliberately coarser and scores below the 5-class final in MCNS/FAFB.
- C+D is heterogeneous; its large groups are not evidence of a single connectivity type.
- BANC still has 3/16 subtypes below floor; no 3–5/min-4 allocation reaches 95% coverage.
- Subtypes are dataset-local; C+D1 in one dataset is not claimed homologous to C+D1 in another.
- Tail removal is a cohort sensitivity, not a label audit.
- Full-set first pass, no hemisphere-balanced resampling.

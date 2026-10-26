# 2026-10-26 — s-CPDN3A-E final connectivity regrouping

> **Follow-up (2026-10-26):** FAFB C/D reference review (`124`) shows the paper C/D labels are not recoverable from vector-v2 or skeleton-shape clustering (spectral ARI .456; shape features ≈0). No morphology-only CB4091 reassignment is defensible; SMP227's B3/D3 split is robust. The MCNS row in this record remains the pre-correction scheme (.3776, 22/23); both morphology corrections are withdrawn. See `records/2026-10-26_type_mapper-fafb-cd-morphology-review/`.



## Question

Can the s-CPDN3 neurons be regrouped under the five broad A–E labels into 3–5 connectivity
subtypes per broad, dropping poor-connectivity/odd individuals, with a better and acceptable
size-weighted Jaccard than the native-type, 26-subgroup and earlier optimized partitions?

## Audit

### Native types

| dataset | native types | size-weighted Jaccard | notes |
|---|---:|---:|---|
| MCNS | 20 | .3281 | base names after merging L/R; CB4091 crosses C/D, SMP227 crosses B/D |
| FAFB | 26 | .3350 | fine `additional_type(s)`: 4/5/7/8/2 across A–E |
| BANC | 22 | .1372 | 18 types with ≥2 neurons scored; 4 singleton types; CB1791 crosses A/D, CB2989 A/E |

Native types are morphology labels, not connectivity clusters. Several are weak: FAFB CB1011 .263,
CB3095 .255 and CB2901 .232; BANC CB1011 .094, CB1338 .030 and CB1709 .000. BANC has four
singleton native types. The cross-broad native individuals are six MCNS neurons and two BANC
neurons; they are flagged, not automatically removed.

### Earlier groupings

| partition | MCNS | FAFB | BANC | floor coverage (MCNS/FAFB/BANC) |
|---|---:|---:|---:|---|
| 5 broad A–E | .172 | .175 | .101 | 0 / 0 / 0 of 5 |
| 100 consensus 26 | .363 | .350 | .168 | 25/26, 21/26, 17/26 |
| 101 optimized k=26 | .373 | .356 | .196 | 25/26, 22/26, 20/26 |
| 101 optimized k=30 | .388 | .371 | .204 | 29/30, 28/30, 22/30 |

The 101 k=30 result is outside the requested 3–5-per-broad range (six per broad) and is kept as
an upper reference only.

## Method

1. **Tail.** For each broad, compute every neuron's mean Jaccard to the other neurons of that
   broad. Drop the lowest **15%** per broad, ties by bodyId. This removes poor-connectivity
   individuals while keeping the A–E labels; it is not a native-label audit. Removed:
   MCNS 24 (A6/B3/C5/D6/E4), FAFB 25 (A6/B4/C5/D6/E4), BANC 17 (A5/B2/C3/D5/E2).
2. **Candidates.** Within each broad, for k=3,4,5, build a consensus of spectral, average,
   complete and Ward partitions on the Jaccard affinity, repair every group to at least
   **four** neurons, and run a local search maximizing the size-weighted Jaccard of that
   partition.
3. **Allocation.** Enumerate all 3^5 allocations of 3–5 subtypes per broad. Require every group
   to have at least four neurons. Choose the allocation maximizing size-weighted Jaccard among
   allocations with at least **95% of groups at/above the DN2 floor**; where 95% is unreachable
   (BANC), take the best coverage available and maximize Jaccard within it.
4. **Checks.** Ten spectral seeds per broad; native-type composition and ARI; no-tail,
   10%/20% tails, partner-count tail, rank-union/vector-v2 candidate affinities.

## Final scheme

| dataset | removed/retained | k | k_A/k_B/k_C/k_D/k_E | size-weighted | mean group | min group | floor | native ARI | native purity | min size | seed ARI |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| MCNS | 24/135 | 23 | 5/4/4/5/5 | **.3776** | .3818 | .2245 | 22/23 | .605 | .859 | 4 | 1.000 |
| FAFB | 25/132 | 23 | 5/4/5/5/4 | **.3746** | .3716 | .2658 | 23/23 | .538 | .811 | 4 | 1.000 |
| BANC | 17/97 | 19 | 5/3/3/5/3 | **.1980** | .1927 | .0776 | 16/19 | .226 | .680 | 4 | 1.000 |

The selected counts are the 95%-coverage choice, not the raw maximum: MCNS k=24/25 reach .3785
but cover 91.7%/88.0% of groups; FAFB k=23 covers 23/23 at the highest mean; BANC cannot reach
95% under 3–5/min-4, so k=19 is its best coverage/mean allocation. MCNS k=23 is the reported
final; the k=24/25 variants are not presented as the selected scheme.

The full subtype table is in `regrouping_groups.csv`; the native composition is carried per
subtype. The final partition is connectivity-driven and merges native types: native ARI is .605
(MCNS), .538 (FAFB) and .226 (BANC), below the finer 101 k=26 partition in MCNS/FAFB but higher
in BANC. Native purity is .859/.811/.680.

## Comparison

| dataset | approach | removed | k | size-weighted | floor coverage | native ARI | native purity |
|---|---|---:|---:|---:|---:|---:|---:|
| MCNS | native types | 0 | 20 | .3281 | .850 | 1.000 | 1.000 |
| MCNS | 100 (26 subgroups) | 0 | 26 | .3627 | .962 | .633 | .906 |
| MCNS | 101 k=26 | 0 | 26 | .3728 | .962 | .640 | .912 |
| MCNS | full 3–5 (same k) | 0 | 23 | .3486 | .913 | .590 | .862 |
| MCNS | **final tail 15%** | 24 | 23 | **.3776** | .957 | .605 | .859 |
| FAFB | native types | 0 | 26 | .3350 | .846 | 1.000 | 1.000 |
| FAFB | 100 (26 subgroups) | 0 | 26 | .3497 | .808 | .633 | .860 |
| FAFB | 101 k=26 | 0 | 26 | .3560 | .846 | .616 | .847 |
| FAFB | full 3–5 (same k) | 0 | 23 | .3356 | .826 | .511 | .777 |
| FAFB | **final tail 15%** | 25 | 23 | **.3746** | 1.000 | .538 | .811 |
| BANC | native types | 0 | 22 | .1372 | .444 | 1.000 | 1.000 |
| BANC | 100 (26 subgroups) | 0 | 26 | .1682 | .654 | .149 | .649 |
| BANC | 101 k=26 | 0 | 26 | .1957 | .769 | .208 | .693 |
| BANC | full 3–5 (same k) | 0 | 19 | .1703 | .684 | .213 | .658 |
| BANC | **final tail 15%** | 17 | 19 | **.1980** | .842 | .226 | .680 |

- The final tail-15% scheme beats native types and 100 on the size-weighted Jaccard in all
  three datasets, and edges 101 k=26 in all three. The gains over 101 are small in MCNS
  (+.0048) and BANC (+.0023) but larger in FAFB (+.0186). BANC's clearer gain is floor
  coverage (.769→.842); MCNS floor coverage is slightly lower (.962→.957).
- At the **same k allocation**, removing the 15% tail raises the weighted mean from
  .3486→.3776 (MCNS), .3356→.3746 (FAFB), .1703→.1980 (BANC). Some of that is smaller groups;
  at matched average neurons/group the tail gains are **+.0102 (MCNS), +.0168 (FAFB),
  +.0142 (BANC)**. The tail effect is real but modest for MCNS.
- The 10% tail reaches .3662/.3552/.1900 at the same k; 20% is infeasible for MCNS/BANC at
  min size 4 and reaches .3758 in FAFB. 15% is the knee.
- A 15% **partner-count** tail instead of the connectivity tail gives .3527/.3466/.1850 —
  weaker than the within-broad connectivity cut.
- Candidate affinity: rank-union is close (.3681/.3726/.1935); vector-v2 is much lower
  (.2811/.2591/.1414). Jaccard affinity is the selected input.

## Tail and odd individuals

The 15% within-broad tail drops 24/25/17 neurons. Three of the six MCNS native-crossing
individuals are in the tail; none of the two BANC crossers are. The remaining crossers are
flagged in `regrouping_members.csv` and retained because their connectivity supports their
broad label. The tail table (`removed_tail.csv`) carries every removed bodyId, native type,
within-broad mean, partner count and rank.

## Stability

Ten spectral seeds per broad (same tail and same k_b) reproduce the selected labels with mean
ARI 1.000 in every broad; the weighted total varies by 0 in the tested seeds. The partition is
therefore stable to the clustering seed, though not to the choice of tail fraction (10→15%
changes the means by up to .019 in FAFB).

## Outputs

`data/profiling_and_comparison/figures/s_cpdn3_regrouping_final/`:

- `native_type_audit.csv` — every native type, size, broad composition and within-type Jaccard.
- `regrouping_members.csv` — one row per retained neuron and subtype.
- `regrouping_groups.csv` — per subtype mean/min/max, floor and native composition.
- `regrouping_by_broad.csv` — per A–E sizes, means and seed stability.
- `regrouping_overall.csv` — per dataset final metrics.
- `removed_tail.csv` — the dropped 15% with scores.
- `approach_comparison.csv` — all tested partitions, tails and affinities.
- `regrouping_comparison.png/.svg` — final vs native/100/101/full/tails.
- `README.md` — the full analysis report.

An earlier formatting pass is preserved as `run_manifest-20261026_025032.json`; it produced the
same counts, with only report-table/figure-label wording changed.

## Gates — all green

- Retained bodyIds are unique and disjoint from the tail; retained + removed equals the
  s-CPDN3 population (159/157/114).
- Every final subtype has at least four neurons; every broad has 3–5 subtypes; the allocation
  sums to the selected k.
- Native/100/101 comparison rows cover all 430 neurons.
- Ten spectral seeds reproduce the labels (ARI ≥ 0.99; measured 1.000).
- The comparison figure is above 50 KB.

## Caveats

- The subtypes are dataset-local. A1 in MCNS is not claimed to be homologous to A1 in FAFB or
  BANC; the five broad labels remain the only cross-dataset vocabulary.
- The 15% tail is a cohort sensitivity, not evidence that removed neurons are mislabelled or
  biologically invalid.
- BANC is the weak volume: three final subtypes are below its DN2 floor and no 3–5/min-4
  allocation reaches 95% coverage.
- MCNS/FAFB contain four-neuron subtypes; the minimum-size rule is a stability floor, not a
  claim of equal reliability.
- Native ARI/purity is descriptive; native types are morphological and the connectivity
  subtypes deliberately merge them.
- Full-set first pass, no hemisphere-balanced resampling.

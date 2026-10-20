# 71 — hemisphere-balanced floor tests for APDN3 / s-CPDN3A-E

**Date**: 2026-10-19 02:41 → 02:55; mean/CI revision 21:56 → 22:06;
group-table revision 2026-10-20 00:28 → 00:48; incremental modes
2026-10-20 01:19 → 01:20; method-colour revision 13:14; clustering-basis revision 13:45; figure-only revision 14:13 → 14:24 ·
**Script**:
`analysis/71_floor_separation_tests.py` ·
**DROCAT**: `c868dd3f6c5a2fe388ae39f2626ab15524212571` on `v4.5.0`,
**`drocat_dirty: false`** (no DROCAT module is on the analysis path) ·
**Grade**: **quotable** (deterministic draws and grid; inputs hash-pinned).

## Question

Which separation of APDN3 / s-CPDN3A-E reaches the non-DN3 floor — the
lowest primary (`jaccard overall`) within-type mean among the non-DN3 clock
types, DN2 in every volume — when only four scores are kept and the sampled
neurons are **hemisphere-equal**? The earlier grid also mixed scores; the
user asked to drop all weighted combinations, add the missing NBLAST, balance
the sides, and extend the s-CPDN3A-E sweep to 30 groups.

## Floor

| volume | DN2 within | n | within pairs |
| --- | ---: | ---: | ---: |
| male-cns:v1.0 | 0.2655 | 4 | 6 |
| flywire_FAFB_v783 | 0.2586 | 3 | 3 |
| banc_v888 | 0.1356 | 3 | 3 |

The floor is a 3–4 neuron point estimate; DN2 rests on 3–6 pairs, so the
benchmark is a wide interval, not a tight constant. It is kept as declared.

## Scores and sampling

- Scores: connectivity `jaccard overall` and `rank_union overall`; morphology
  `vector_v2` and `NBLAST`. **No weighted mixtures.** The figure plots the
  three non-NBLAST scores; NBLAST remains scored and stored in every table
  (`plot_scores` in the manifest).
- Jaccard is used directly as an affinity; `rank_union`, `vector_v2` and
  `NBLAST` are shifted with `(s + 1) / 2`.
- Side assignment: FAFB from the axis `_L`/`_R` suffix; MCNS from the native
  suffix or `somaSide`; BANC from `Soma side`.
- Each group/volume is subsampled to `2·min(n_L, n_R)` neurons, drawing the
  same number from each side, for **10 seeded draws**
  (`SeedSequence(20261019, draw, group, volume)`). **k is the number of
  groups, not the draw count.**
- Clustering: `SpectralClustering(n_clusters=k, affinity='precomputed',
  assign_labels='kmeans', random_state=0, n_init=50)` on the symmetrized
  (diagonal 1, clipped 0–1) method affinity. The partition and its
  `jaccard overall` minimum are recomputed per draw; the grid stores the
  **mean** minimum and its 95% confidence interval (t, n=10), with the median
  and 5th/95th percentiles retained for audit. A separation passes only when
  the **mean minimum** clears the floor.

- **NBLAST is symmetry-variant.** It scores raw dotprops without mirroring
  and averages both orientations. Its bodyId matrix includes contralateral
  pairs, which the backend excludes from NBLAST type means because mirrored
  arbors score at chance. The sampled tests cluster on the raw bodyId matrix;
  the 73 no-sampling view zeroes cross-side NBLAST affinities before
  clustering. NBLAST is scored and tabulated but omitted from the figures
  (revision 14:18). The 73 custom figures add an average-linkage hierarchical
  sensitivity violin on the same draws; this floor grid and its verdicts stay
  spectral (revised 14:39).

Side balance and sample size:

| group | volume | total | L | R | unknown | balanced n |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| APDN3 | MCNS / FAFB / BANC | 12 | 6 | 6 | 0 | 12 |
| s-CPDN3A-E | male-cns:v1.0 | 159 | 80 | 79 | 0 | 158 |
| s-CPDN3A-E | flywire_FAFB_v783 | 157 | 78 | 79 | 0 | 156 |
| s-CPDN3A-E | banc_v888 | 114 | 57 | 51 | **6** | 102 |

The six BANC neurons without a `Soma side` are excluded from the balanced
sample (their bodyIds are in the source matrices; the side table is the
authority). The balanced BANC test therefore uses 102 of 114 neurons.

Grid: k=2…6 for APDN3 (12 neurons; k=6 is the largest with every group at
least two neurons) and **k=2…30** for s-CPDN3A-E. Partitions with a group of
fewer than two neurons are skipped, so some high-k series stop before 30.

## Findings

- **APDN3 clears the floor with both connectivity scores.** At k=2 the
  jaccard and rank-union partitions are the same 4/8 split, with means
  **0.2866 / 0.2622 / 0.1858** (MCNS/FAFB/BANC) against 0.2655 / 0.2586 /
  0.1356; the 95% CI is zero because APDN3's balanced sample is all 12
  neurons. BANC's two morphology scores also clear the floor at k=2
  (`vector_v2` 0.1533, NBLAST 0.1405 vs 0.1356); MCNS and FAFB morphology
  stay below it.
- **s-CPDN3A-E never clears the floor at k≤30 on the mean.** Best mean per
  method (k at the maximum):

  | volume | jaccard | rank_union | NBLAST | vector_v2 | floor |
  | --- | ---: | ---: | ---: | ---: | ---: |
  | male-cns:v1.0 | 0.2421 (26) | **0.2454 (15)** | 0.1420 (10) | 0.1344 (14) | 0.2655 |
  | flywire_FAFB_v783 | **0.2493 (21)** | 0.2468 (20) | 0.1748 (26) | 0.1181 (18) | 0.2586 |
  | banc_v888 | 0.0846 (6) | **0.0899 (11)** | 0.0674 (4) | 0.0658 (3) | 0.1356 |

  The two connectivity scores are the closest series, but they stay below the
  floor in every volume; the best means occur at low-to-mid k and the high-k
  series fall back. **NBLAST is not an exception**: it is the second-lowest
  series in every volume. Increasing the group count to 30 does not cross the
  floor.
- **Hemisphere balancing does not rescue A-E.** The best balanced means are
  0.2421 (MCNS), 0.2493 (FAFB) and 0.0846 (BANC); the conclusion is unchanged.
  The whiskers are now 95% CIs, which are tight for most cells and widest in
  the high-k BANC and FAFB partitions.
- **Best-pair grouping clears the floor only for a pairable core.** At the
  floor, a maximum-cardinality matching covers **158/159** (MCNS),
  **156/157** (FAFB) and **110/114** (BANC) neurons, with minimum pair values
  **0.2667 / 0.2600 / 0.1364**; the leftovers are 1 / 1 / 4 singletons. The
  maximum-minimum pairing at maximum positive coverage reaches
  **0.2778 / 0.2632 / 0.1200** over 158 / 156 / 112 neurons, so MCNS and FAFB
  clear the floor with one leftover, while BANC must leave four out. These are
  55–79 pairs (k≈58–80), not a k≤30 partition: the high value comes from
  selecting a pairable core, not from clustering the whole type. Both
  diagnostics are in the supplementary table.

The scatter makes the result visible: APDN3's jaccard/rank-union points sit
above the dashed floor at k=2; the A-E series stay below it across the whole
k≤30 sweep, with NBLAST and vector_v2 the lowest.

## Mean/median audit (22:06)

The type-average bodyId Jaccard is a **mean** over within-type bodyId pairs:
`ConnectivityProfileComparer._compute_type_avg_bodyid_matrices` averages the
pair scores with `np.mean` for the diagonal, and the floor's `within_mean`
uses the same mean. The earlier scatter aggregated the ten per-draw minima
with a median, so its point did not share the floor/type-view statistic. The
grid now stores `mean_min_within` with `ci95_low/high` (t, n=10) and the
scatter uses them; `median_min_within` and `p05/p95_min_within` remain for
audit. Switching the statistic does not change the verdict: **0 of 293**
A-E cells clear the floor on the mean.

## Group-level audit (2026-10-20 00:48)

`group_tests.csv` stores every group's within-type mean for every valid draw.
The scatter's point is the **minimum** across those groups (mean over draws),
not the individual group means. In draw 0:

- FAFB jaccard k=21: **16/21** group means above 0.2586; min 0.249,
  max 0.442.
- MCNS rank-union k=15: **12/15** above 0.2655; min 0.250, max 0.464.
- BANC rank-union k=11: **6/11** above 0.1356; min 0.080, max 0.316.

So many groups cross the floor even though the weakest group does not. The
bodyId heatmap values >0.5 are single pairs; a group's mean dilutes them with
all the other pairs in that group.

## Run modes (2026-10-20 01:19 → 01:20)

- **Default** runs the full grid and writes every table/figure in place; the
  folder is never wiped, so untouched files keep their bytes.
- **`--reuse-grid`** reads the stored draw/group tables and the supplementary,
  membership and balance tables, then rebuilds only `floor_tests.csv`,
  `group_tests.csv`, the figure, report and manifest — no clustering, and no
  rewrite of the input tables.
- **`--figure-only`** redraws the scatter from the stored grid and refreshes
  `figure_manifest.json`.

## Deliverables

`data/profiling_and_comparison/standalone_type_comparisons/floor_separation_tests/`
(4.4 MB):

- `tables/floor_definition.csv`, `tables/non_dn3_within.csv` — the floor and
  every non-DN3 within mean;
- `tables/sampling_balance.csv` — side counts, unknown-side count and the
  balanced sample size;
- `tables/floor_tests.csv` — **338** aggregate rows (group × volume × method
  × k) with mean, 95% CI, median, 5th/95th percentile, representative sizes,
  floor and pass flags;
- `tables/draw_tests.csv` — **3,090** raw draw rows (sizes, `group_within`
  means JSON, minimum, floor and pass flag);
- `tables/group_tests.csv` — **37,266** rows, one per group per valid draw
  (size, mean Jaccard, `is_min`);
- `tables/supplementary_tests.csv` — **9** rows: three settled-subtype
  summaries and six pair-matching rows (`pair_matching_at_floor`,
  `pair_matching_maxmin`);
- `tables/recommended_members.csv`, `tables/split_summary.csv` — **27** rows:
  APDN3 jaccard/rank-union 2-way memberships and A-E subtype summaries;
- `figures/floor_scatter.png` — six-panel scatter with mean points and 95% CI
  whiskers;
- `figures/floor_scatter.svg` — PPT-safe vector export (editable Arial text,
  transparent background);
- `report.html` + `README.md` + `open_report_in_chrome.command`.

Prior manifests are preserved beside `run_manifest.json`; the latest
incremental pass preserved `run_manifest-20261020_012040.json`.

## Figure refinement (13:29; alpha 13:35; marker size 13:41; ylim 13:47; mean/CI 22:10)

The figure was redrawn from the stored tables at 22:10 after the statistic
revision: points are the ten-draw **mean**, whiskers are the **95% CI**
(t, n=10), and the marker/alpha/ylim styling below is unchanged. The earlier
styling pass followed
`/Users/apple/Desktop/Learning_Memory/Tmaze_LM_codes/SWARM_BAR_PLOT_SPEC.md`:

- no background grid; top and right spines hidden;
- marker face alpha 0.6 with a solid, opaque edge; mean points carry 95% CI
  whiskers;
- s-CPDN3A-E ylim set to **−0.02 … 0.30** so the BANC values at 0 are visible;
- `svg.fonttype='none'`, `pdf.fonttype=42`, Arial, transparent background,
  tight bounding boxes; the SVG carries 110 `<text>` elements (editable, not
  paths);
- the report links the SVG beside the PNG; the run manifest's data hashes stay
  valid and the figure hashes are in `figure_manifest.json`
  (PNG 395,032 B / SVG 272,754 B).

**Alpha root cause and fix.** The first pass passed `color=color` together
with `markerfacecolor=to_rgba(color, 0.6)` and `ecolor=to_rgba(color, 0.6)`
to `errorbar`; Matplotlib's `color` then overrode the RGBA face/error colors,
so the SVG held only four `fill-opacity: 0.6` entries (the manually built
legend handles) and every data marker was solid. The redraw separates the two
artists: `errorbar(fmt='none', ecolor=face)` draws the whiskers, and
`scatter(facecolors=face, edgecolors=color)` draws the markers with an opaque
edge. The SVG now has 1,018 `fill-opacity: 0.6` and 1,018
`stroke-opacity: 0.6` entries; the 82 scatter markers carry
`fill-opacity: 0.6` with an opaque 0.7 pt edge. The s-CPDN3A-E scatter
area is **10** (`s=22` top, `s=10` bottom); the whiskers are now 95% CIs; the "no method clears" note moved to the upper left so it does not collide with the BANC values at 0.

Method colours are now a non-theme, no-red palette at 70% HSL saturation,
ordered jaccard → rank_union → vector_v2: `#C9A227` (muted yellow-gold),
`#9374B0` (muted purple), `#33A7B3` (muted cyan). They replace the old
blue/green/orange that collided with the MCNS/BANC/FAFB theme colours and the
earlier charcoal jaccard. The spec's export, font and spine requirements are
applied.

**14:13 → 14:24 revision.** NBLAST was removed from the figure (it stays in
the tables), jaccard first took its brown and then a muted yellow-gold
`#C9A227`, and the 2×3 canvas widened from 14 in to **16.8 in**, so each axis
is 20% wider; the APDN3 k=2 labels were staggered so `jaccard k=2` and
`rank k=2` no longer overlap. The figure was redrawn three times from the
stored grid (`--reuse-grid`), preserving the tables byte-for-byte.

## Gates — all green (6)

The census's non-DN3 minimum is DN2 in every volume; every group/volume has
at least two neurons on each side; every tested partition has no group under
two neurons; the APDN3 jaccard 2-way split passes the floor in every volume;
the grid, raw draws, group means, supplementary and membership tables are
present; the
scatter is above the 50 KB floor and the report embeds it.

## Decisions

- **Only four scores** are tested. The weighted mixtures and the
  rank-union+morphology supplementary tests were removed as the user
  requested; the settled subtypes and pair matching remain as label-level
  and fragmentation references, not as clustering methods.
- **Hemisphere-equal sampling**, not post-hoc hemisphere weighting: every
  draw draws the same number from each side, so the partition itself is fit on
  a balanced population. The cost is that the majority side loses a few
  neurons per draw and six BANC neurons without a side are excluded.
- The criterion is the **minimum** within-group jaccard, not the weighted
  mean: a split is only useful if every subgroup clears the floor. The
  statistic is the **mean** across ten draws with a 95% CI; the earlier median
  did not match the mean-based type view and floor.
- Pairing the best two neurons is a **selection of a pairable core** with
  1–4 leftover singletons, not a k≤30 partition. It is recorded as a
  supplementary diagnostic, not as a replacement clustering method.
- k=30 is the A-E cap; APDN3's 12 neurons cap it at k=6. The high-k partitions
  are increasingly unstable (wide whiskers) and some are skipped when a group
  would fall below two neurons.
- The analysis reads committed matrices; no DROCAT module runs on the path.

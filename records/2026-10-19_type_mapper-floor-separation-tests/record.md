# 71 — hemisphere-balanced floor tests for APDN3 / s-CPDN3A-E

**Date**: 2026-10-19 02:41 → 02:55 · **Script**:
`analysis/71_floor_separation_tests.py` ·
**DROCAT**: `0a8eb37bee9e10adf7225479104e36670894919d` on `v4.5.0`,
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
  `vector_v2` and `NBLAST`. **No weighted mixtures.**
- Jaccard is used directly as an affinity; `rank_union`, `vector_v2` and
  `NBLAST` are shifted with `(s + 1) / 2`.
- Side assignment: FAFB from the axis `_L`/`_R` suffix; MCNS from the native
  suffix or `somaSide`; BANC from `Soma side`.
- Each group/volume is subsampled to `2·min(n_L, n_R)` neurons, drawing the
  same number from each side, for **10 seeded draws**
  (`SeedSequence(20261019, draw, group, volume)`). The partition and its
  `jaccard overall` minimum are recomputed per draw; the grid stores the
  median and 5th/95th percentiles. A separation passes only when the
  **median minimum** clears the floor.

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
  jaccard and rank-union partitions are the same 4/8 split, with medians
  **0.2866 / 0.2622 / 0.1858** (MCNS/FAFB/BANC) against 0.2655 / 0.2586 /
  0.1356; the 5th percentiles equal the medians because APDN3's balanced
  sample is all 12 neurons. The morphology scores do not pass: `vector_v2`
  and `NBLAST` stay below the floor at every tested k.
- **s-CPDN3A-E never clears the floor at k≤30.** Best medians per method:

  | volume | jaccard | rank_union | NBLAST | vector_v2 | floor |
  | --- | ---: | ---: | ---: | ---: | ---: |
  | male-cns:v1.0 | 0.2421 | **0.2491** | 0.1431 | 0.1323 | 0.2655 |
  | flywire_FAFB_v783 | **0.2493** | 0.2474 | 0.1748 | 0.1212 | 0.2586 |
  | banc_v888 | 0.0857 | **0.0947** | 0.0679 | 0.0657 | 0.1356 |

  The two connectivity scores are the closest series, but they plateau
  around 0.24–0.25 on MCNS/FAFB and 0.09 on BANC; NBLAST and vector_v2 are
  lower still. **NBLAST is not an exception**: it is the second-lowest series
  in every volume. Increasing the group count to 30 does not cross the floor.
- **Hemisphere balancing does not rescue A-E.** The balanced MCNS jaccard
  maximum is 0.2421 (unbalanced earlier: 0.2284); FAFB 0.2493 (unchanged);
  BANC 0.0857 (0.0853). The conclusion is unchanged, and the whiskers on the
  scatter show the sampling spread (the high-k BANC and FAFB partitions are
  the least stable).
- **Fragmentation is still the only A-E route.** A maximum matching of pairs
  above the floor finds **79 / 77 / 54 pairs** covering 158 / 157 / 108
  neurons, with minimum pair values 0.2679 / 0.2609 / 0.1364; the leftovers
  are singletons. This is a pair fragmentation, not a meaningful type
  partition, and is stored in the supplementary table only.

The scatter makes the result visible: APDN3's jaccard/rank-union points sit
above the dashed floor at k=2; the A-E series stay below it across the whole
k≤30 sweep, with NBLAST and vector_v2 the lowest.

## Deliverables

`data/profiling_and_comparison/standalone_type_comparisons/floor_separation_tests/`
(1.0 MB):

- `tables/floor_definition.csv`, `tables/non_dn3_within.csv` — the floor and
  every non-DN3 within mean;
- `tables/sampling_balance.csv` — side counts, unknown-side count and the
  balanced sample size;
- `tables/floor_tests.csv` — **338** aggregate rows (group × volume × method
  × k) with median, 5th/95th percentile, representative sizes, floor and pass
  flag;
- `tables/draw_tests.csv` — **3,090** raw draw rows;
- `tables/supplementary_tests.csv` — **6** rows: the five settled subtypes and
  pair matching (no clustering method);
- `tables/recommended_members.csv`, `tables/split_summary.csv` — **27** rows:
  APDN3 jaccard/rank-union 2-way memberships and A-E subtype summaries;
- `figures/floor_scatter.png` — six-panel scatter with 5–95% whiskers;
- `figures/floor_scatter.svg` — PPT-safe vector export (editable Arial text,
  transparent background);
- `report.html` + `README.md` + `open_report_in_chrome.command`.

The prior grid's manifest is preserved as
`run_manifest-20261019_022339.json`.

## Figure refinement (13:29; alpha 13:35; marker size 13:41; ylim 13:47)

The data grid is unchanged; `--figure-only` redrew the figure from the stored
tables and added the vector export, following
`/Users/apple/Desktop/Learning_Memory/Tmaze_LM_codes/SWARM_BAR_PLOT_SPEC.md`:

- no background grid; top and right spines hidden;
- marker face alpha 0.6 with a solid, opaque edge; the 5–95% whiskers remain;
- s-CPDN3A-E ylim set to **−0.02 … 0.30** so the BANC values at 0 are visible;
- `svg.fonttype='none'`, `pdf.fonttype=42`, Arial, transparent background,
  tight bounding boxes; the SVG carries 110 `<text>` elements (editable, not
  paths);
- the report links the SVG beside the PNG; the run manifest's data hashes stay
  valid and the figure hashes are in `figure_manifest.json`
  (PNG 392,325 B / SVG 276,235 B).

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
area is **10** (`s=22` top, `s=10` bottom); the error bars are unchanged; the "no method clears" note moved to the upper left so it does not collide with the BANC values at 0.

Method colours are retained as the established encoding; the spec's export,
font and spine requirements are applied.

## Gates — all green (6)

The census's non-DN3 minimum is DN2 in every volume; every group/volume has
at least two neurons on each side; every tested partition has no group under
two neurons; the APDN3 jaccard 2-way split passes the floor in every volume;
the grid, raw draws, supplementary and membership tables are present; the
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
  mean: a split is only useful if every subgroup clears the floor.
- k=30 is the A-E cap; APDN3's 12 neurons cap it at k=6. The high-k partitions
  are increasingly unstable (wide whiskers) and some are skipped when a group
  would fall below two neurons.
- The analysis reads committed matrices; no DROCAT module runs on the path.

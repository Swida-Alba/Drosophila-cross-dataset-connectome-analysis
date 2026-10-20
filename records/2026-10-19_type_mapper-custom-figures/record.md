# 73 — custom figures: filled floor scatter, 21-type heatmaps, APDN3 + s-CPDN3A-E bodyId Jaccard and vector_v2 heatmaps

**Date**: 2026-10-19, initial pass 17:34 → 17:50; final figure passes
21:03 → 23:29; group-view revision 2026-10-20 00:52 → 01:02; group-mean
revision 01:09 → 01:13; incremental modes 01:20; violin revision
12:44 → 13:19; method-colour revision 13:14; x-label revision 13:29 → 13:32; colorbar-decimals revision 13:36; violin-means revision 13:41; clustering-basis revision 13:45; no-sampling view 13:54; NBLAST-removal / k=30 / wider-axis / yellow-jaccard revision 14:13 → 14:24; hierarchical sensitivity view 14:39; bodyId canvas-margin fix 16:45; bodyId vector_v2 pages 19:19; per-type vector_v2 order 19:34; side-midline
cache/vector-page rerun 20:48; color-panel seeding 20:57; row-normalized vector pages 21:06; FAFB zero-spatial correction 21:37 · **Script**:
`analysis/73_custom_figures.py` ·
**DROCAT**: `98baf293` for the 21:37 corrected vector pages; the 20:57
heatmaps used `74519e9`, the 20:48 vector pages `bc5646c1`, earlier floor/
heatmap runs `6e706d0e`. **`drocat_dirty: true`** — a parallel session has
unrelated edits; the morphology/vispath files are committed at
`98baf29`/`74519e9`/`bc5646c1`.

## Question

Create `data/profiling_and_comparison/figures/` with custom versions of the
floor scatter, the 21-type Jaccard heatmaps, and the bodyId Jaccard heatmaps
of APDN3 + s-CPDN3A-E.

## 1. Floor scatter — three plotted methods at every k

**Revision 14:13 → 14:24 (2026-10-20).** NBLAST is removed from every
plotted floor view; it remains scored in the stored tables (71 grid, filled
draw/group tables, no-sampling table) for audit. Jaccard first took NBLAST's
brown at 14:18, then a muted yellow-gold `#C9A227` at 14:24; the other hues
are unchanged (`#9374B0` rank_union, `#33A7B3` vector_v2). The violin is restored to **k≤30** for s-CPDN3A-E,
and every 2×3 canvas is widened from 14 in to **16.8 in** (each axis 20%
wider).

The floor tests are the existing APDN3 / s-CPDN3A-E comparison matrices in
`standalone_type_comparisons/connectivity`. Their 21-type profiling subsets
are identical for Jaccard, rank-union and vector_v2 (max |Δ| 0.0); the MCNS
NBLAST matrices differ by at most **7.4e-4**, which can flip partitions at
high k. The 3,090 original draws are copied unchanged; the **990** filled
draws use the profiling/morphology store. The original scatter had gaps
because a (method, k, draw) was skipped when spectral clustering produced a
group with fewer than two neurons: a singleton
has no within-group pair, so the minimum within-group Jaccard is undefined.
For this custom version every failing partition is repaired:

- a singleton group receives the most similar neuron from the largest donor
  group;
- an empty group receives the donor's outlier (lowest mean similarity to the
  donor's other members);
- the move repeats until every group has at least two neurons.

n is at least 2k for every tested cell, so the repair is always feasible.
**990 of 4,080 draws were filled**, across **132 of 408** group × volume ×
method × k cells; every cell now has 10 draws. Filled draws carry
`filled=True` in `draw_tests_filled.csv`. The original floor-test folder is
untouched.

The custom scatter uses the same presentation as the refined original: no
grid, hidden top/right spines, 0.6 face alpha with a solid edge, `s=22` for
APDN3 and `s=10` for s-CPDN3A-E, and the s-CPDN3A-E ylim −0.02…0.30. Points
are the **mean** of the ten draws and whiskers are the **95% confidence
interval** (t, n=10); the median and 5–95 percentiles remain in
`floor_tests_filled.csv` for audit. Both PNG and the PPT-safe editable SVG are
stored. A second copy, `floor_scatter_swarm.png/svg`, keeps the same mean
markers (`s=22` APDN3 / `s=10` A-E) and adds every raw draw as an **s=2**
point, with a deterministic horizontal offset per k/method; the mean+CI copy
is unchanged. A third copy, `floor_scatter_group_swarm.png/svg`, plots **every
group mean** as an s=2 point at its k, rings the weakest group of each draw
and overlays the mean of those per-draw minima; `group_tests_filled.csv`
stores one row per group per draw. It shows why the minimum can stay below
the floor while many groups clear it: e.g. FAFB jaccard k=21 has 16 of 21
group means above 0.2586, with the weakest at 0.249. A fourth copy,
`floor_scatter_group_mean.png/svg`, averages the k group means **per draw**,
then plots the mean of those per-draw averages with a **95% CI across draws**;
`group_mean_tests_filled.csv` stores that aggregate. It is the average-group
counterpart of the minimum scatter: the average group clears the floor in
**186 of 408** A-E cells (182 at the CI lower bound), versus **0 of 348** for
the minimum statistic. A fifth copy, `floor_scatter_group_violin.png/svg`,
replaces the errorbar with a **violin of each group's mean across the ten
draws (k values)** and
omits the DN2 floor; s-CPDN3A-E runs to **k=30** (APDN3 at k=6). The dotted
line and shaded **±1 SD band** are the **14 non-DN3 types** (0.499 MCNS /
0.478 FAFB / 0.351 BANC), drawn in each volume's **blended theme colour**
(`#536CA3` / `#F07310` / `#579128`). The center point is the **mean of those
k group means**, marked with the method's shape (○ jaccard, □ rank_union,
△ vector_v2); NBLAST is retained in the tables but omitted from the figure.
The y-axis lower bound is **−0.05**. Violins keep a
thin method-coloured edge; center markers are **edge-free**. The violin fill alpha is **0.35**
and the center alpha **0.6**, so overlapping distributions mix while the
outlines still delimit each shape. The vector_v2 triangle marker is **1.5×**
the others' area (`s=18` vs `s=12`). The non-DN3 cohort excludes APDN3,
**l-CPDN3** and s-CPDN3A-E; l-CPDN3's own within-type means are
0.514 / 0.625 / 0.690, so it is not in the line. The violin shows
the group-level similarity distribution, including its long tails;
`group_tests_filled.csv` holds the values. `group_mean_draws_filled.csv`
remains the 4,080 per-draw averages used by the CI copy. Method colours avoid
the theme bands and sit at 70% HSL saturation, ordered jaccard → rank_union →
vector_v2: `#C9A227`, `#9374B0`, `#33A7B3`; jaccard is a muted yellow-gold,
none is red, and the three replace the blue/green/orange that collided with
MCNS/BANC/FAFB. The violin packs the three plotted methods
within ±0.17 of k, leaving more space between k values.

### Basis of regrouping (2026-10-20 13:45)

`k` is the number of **spectral-cluster groups**, not a draw count; the ten
draws are **hemisphere-balanced subsamples**. For each method, k and draw:

- affinity: jaccard raw; rank_union / vector_v2 / NBLAST `(s + 1) / 2`;
- symmetrize `A = (A + Aᵀ) / 2`, set the diagonal to 1, clip to 0–1;
- `SpectralClustering(n_clusters=k, affinity='precomputed',
  assign_labels='kmeans', random_state=0, n_init=50)` (`_spectral`);
- groups under two neurons are repaired in the custom fill by moving the most
  similar donor neuron; the source grid skips those draws.

A group's value is the mean off-diagonal Jaccard of its members. The violin
uses each group's mean over the ten draws (k values), and the center is the
mean of those k group means. APDN3 uses k=2–6; s-CPDN3A-E uses k=2–30 on the
violin and in the floor tables.

### No-sampling view and NBLAST hemispheres (2026-10-20 13:54; revised 14:18)

NBLAST is **symmetry-variant**: it scores raw-skeleton dotprops without
mirroring and averages both query orientations. The backend therefore
excludes contralateral (L↔R) pairs from NBLAST **type means** — mirrored
arbors score at chance (median −0.03 vs 0.89 ipsilateral) — while vector_v2
is lateral-normalized and keeps them. The bodyId NBLAST matrix itself still
contains cross-side scores.

The no-sampling copy (`floor_scatter_group_violin_nosample.png/svg`,
`group_tests_nosample.csv`) runs **one spectral clustering per method/k on
the full group** (no draws). For NBLAST, cross-side affinities are set to 0
before clustering; the reported group value remains **Jaccard**. Each violin
is the k group means and the center is their mean; **k is the group count**,
not a draw count, and s-CPDN3A-E now runs to k=30 (5,808 table rows, 1,452
per method). NBLAST rows remain in the table but are **not plotted**; the
sampled tables likewise keep NBLAST even though the sampled violin no longer
draws it. The sampled violin's NBLAST clustering used the raw bodyId matrix,
cross-side chance scores included.

### Hierarchical sensitivity view (2026-10-20 14:39)

The classification-side reading of the groups is now drawn as an additive
violin copy: **average linkage on `1 − affinity`**, cut to k groups, on the
same ten hemisphere-balanced draws and k=2–30. It uses the three plotted
methods, the same Jaccard group statistic and the same singleton repair;
43,560 group rows, **1,819 of 3,060 draw-partitions repaired** (59.4%).
`floor_scatter_group_violin_hierarchical.png/svg` and
`group_tests_hierarchical.csv` are new; the spectral floor test, the scatter
and the other violins are unchanged. The figure subtitle marks it a
sensitivity view.

A read-only audit of the same draws (average/complete linkage, repaired, scored
by Jaccard) found:

- s-CPDN3A-E still has **0 of 261** cells where the ten-draw mean minimum
  reaches the floor under spectral and under both hierarchical linkages. For
  average linkage the minimum is lower in **67 of 87** jaccard cells (median
  Δ −0.050), 60 of 87 rank_union and 71 of 87 vector_v2; the group-mean view
  also drops (129 → 114 passing cells of 261).
- APDN3 keeps the **k=2** pass under average linkage: 7 of 9 dataset × method
  cells, with the jaccard/rank minimum matching spectral to machine precision.
  Complete linkage loses the FAFB jaccard k=2 cell (6 of 9); single linkage
  needs 97% repair and is not viable.
- The hierarchical advantage is nesting before repair, but high-k cuts produce
  singleton groups and the repair breaks strict nesting. It therefore remains
  a sensitivity/classification view, not a replacement for the primary
  partitioner.

### Statistic audit: means and best pairs

The type-average bodyId Jaccard is a **mean** over within-type bodyId pairs:
`ConnectivityProfileComparer._compute_type_avg_bodyid_matrices` averages the
pair scores with `np.mean`, and the floor's `within_mean` is the same mean.
The original floor grid aggregated the ten per-draw minima by median, so the
scatter point did not share the floor/type-view statistic. The custom scatter
now uses the mean with a 95% CI; the verdict is unchanged — **0 of 348**
A-E cells in the filled grid clear the floor on the mean (0 of 293 in the
source grid). The best A-E means are 0.2493 (FAFB
jaccard, k=21), 0.2454 (MCNS rank-union, k=15) and 0.0899 (BANC rank-union,
k=11).

The **best-two grouping** is a selection, not a full partition. At the floor,
a maximum-cardinality matching covers 158/159 (MCNS), 156/157 (FAFB) and
110/114 (BANC) neurons with minimum pairs 0.2667 / 0.2600 / 0.1364; the
leftovers are 1 / 1 / 4 singletons. The max-min pairing at maximum positive
coverage reaches 0.2778 / 0.2632 / 0.1200 over 158 / 156 / 112 neurons, so
MCNS and FAFB clear the floor with one leftover, BANC does not when two more
neurons are included. The grouping is 55–79 pairs (k≈58–80), and the high
value comes from leaving the divergent neurons out. The source diagnostics
are in the 71 supplementary table; the source record is
`records/2026-10-19_type_mapper-floor-separation-tests/`.

## 2. 21-type Jaccard — type average of bodyIds

Per volume the 21 × 21 `type_avg_bodyid_similarity_jaccard_overall.csv` was
reordered to `docs/type_order.md` **with APDN3 and l-CPDN3 swapped**, so the
APDN3 + s-CPDN3A-E block is contiguous; the CSV uses the same display order.
No clustering (`init_clustered=False`); the clustering, transpose and reorder
controls are hidden so the frame cannot become invalid. A **solid frame**
encloses the six-type diagonal block (data range 14.5–20.5 in both axes), and
each page embeds the **bodyId-level expansion** in an iframe and links the
full bodyId page. Three vispath heatmaps are stored, plus the reordered
matrices. Each heatmap uses a **white → dataset-theme ramp** (80% theme + 20%
Jaccard red, the same blend as the bodyId pages) instead of the plain red
Jaccard ramp. The vispath weight channel was relabeled **“Jaccard
(type-average bodyIds)”** and the meaningless ratio option was removed; the
backend still renders the heatmap.

## 3. APDN3 + s-CPDN3A-E bodyId Jaccard

The bodyId matrix is **sliced from the live 21-type profiling run**
(`profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261018_170625`), not from a new
combined run. The profiling bodyId matrix already contains the cross
APDN3 ↔ s-CPDN3A-E scores; the six-label subset is:

| volume | bodyIds | matrix |
| --- | ---: | ---: |
| male-cns:v1.0 | 171 | 171 × 171 |
| flywire_FAFB_v783 | 169 | 169 × 169 |
| banc_v888 | 126 | 126 × 126 |

Axes are grouped by the six type names in the documented type order —
APDN3, s-CPDN3A, B, C, D, E — and the bodyIds are clustered **within each
type** with average linkage on 1 − Jaccard. There is **no global clustering**;
the page opens on the custom “Original” order with the **y-axis reversed**, so
APDN3 (the first canonical row) is at the top and the six type blocks sit on
the main diagonal (columns still run APDN3 → E left to right). The matrix and
the stored CSV both keep the canonical APDN3 → E order; only the axis
direction is reversed. The backend's Clustered/transpose controls are hidden
so the type-block order cannot become invalid. Three vispath heatmaps and the
ordered matrices / axis-order tables are stored. The weight channel is labeled
**“Jaccard (bodyId)”**. `zero_fractions.csv` audits the zero pattern per block
and volume.

### Equalized bodyId canvas margins (2026-10-20 16:32)

At a fixed canvas size the three bodyId pages previously rendered different
matrix boxes — 471 / 444 / 402 px for MCNS / FAFB / BANC at 800 × 880 —
because vispath derived the left/bottom margins from each volume's longest
bodyId labels (215/235, 243/263, 285/305). DROCAT now exposes
`heatmap_margins()` plus `margin_left` / `margin_bottom` on
`VisConnMatInteractive` (DROCAT `6e706d0e`); 73 computes one margin pair from
all three label sets and passes it to every page. The bodyId pages share
**left 285, bottom 305** natively — no post-render rewrite. Verified in
Chrome: at **800 × 880** with square cells locked all three matrices are
**402 × 402 px**; with square cells unlocked at **800 × 800** all three plot
areas are **402 × 395 px**. No values, ordering or type frames changed; the
manifest records `bodyid_heatmaps.*.canvas_margins`. DROCAT's vispath suite:
**240 passed, 3 skipped**, including the new pinned-margin test.

### Why the bodyId heatmaps show many zeros

A Jaccard zero means the two neurons share no connectivity partners; it is a
real value, not a missing entry. Block counts (`zero_fractions.csv`):

| volume | APDN3 within | A-E within | APDN3 × A-E | all |
| --- | ---: | ---: | ---: | ---: |
| MCNS | 0.0% | 5.6% | 39.8% | 10.1% |
| FAFB | 0.0% | 6.4% | 34.0% | 10.0% |
| BANC | 0.0% | 31.7% | 44.4% | 33.6% |

The A-E block has exactly the standalone A-E report's zero fraction (and the
same values, max |Δ| 0.0). The extra zeros are the **APDN3 × A-E cross block**,
where the two cell groups share few partners. The standalone A-E report has no
APDN3 block; it also offers separate bodyId cards per metric. Jaccard,
weighted Jaccard and cosine share the zero pattern (no shared partners ⇒ 0),
while `rank_corr`/`rank_corr_union` have almost no exact zeros because they are
signed correlations. A zero in the custom Jaccard heatmap therefore does not
mean a missing measurement.

### Dataset colours, row orientation and type-range axes

Every custom heatmap uses the documented dataset theme colour, blended in
linear RGB with 20% of the Jaccard red `#a50f15` (80% theme, 20% red):

| volume | theme | blended top |
| --- | --- | --- |
| FAFB | `#FF7F0E` | `#F07310` |
| MCNS | `#1F77B4` | `#536CA3` |
| BANC | `#2CA02C` | `#579128` |

The ramp is white at 0 → blended top at 1; the colorbar label is Jaccard and
the ticks are decimal. The three 21-type heatmaps and the three bodyId
heatmaps use the same per-volume ramps; only the bodyId pages carry the
type-range axis and the label toggle.

The bodyId axes show **one type label per bodyId block at its centre**, with
**no major tick marks**; minor ticks mark every type boundary, and a **dashed
frame encloses each type's diagonal sub-matrix** (the within-type bodyId
block) rather than full-width/full-height boundary lines. The matrix keeps
the canonical APDN3 → E order and the y-axis is pinned reversed, so **APDN3
is at the top** and the six type blocks sit on the main diagonal; columns
still run APDN3 → E. The label toggle is visible (“🏷️ Hide Labels” / “🏷️ Show
Labels”) and collapses/restores the six type labels without touching the
colorbar. The Clustered/transpose controls stay hidden so the block order
cannot become invalid.

### Label-toggle render fix

The first attempt called two `Plotly.relayout`s back-to-back per timer (type
ticks, then visibility). Plotly applied the second call's axis object over the
first, so the page fell back to `tickmode: "auto"` and showed numeric ticks;
the button and shape layer survived, which made the failure look partial.
The page now issues **one** relayout carrying the ticks, boundaries and the
visibility flag; toggle clicks reuse the same function. Verified in Chrome on
the loaded page: `tickmode: "array"`, six labels on both axes, and the toggle
sets `showticklabels` false/true while preserving `ticktext`.

### Square-cell lock and axis properties

The injected type-axis relayout originally passed only tick properties, and
Plotly dropped the page's axis constraints with it: `autorange` reverted from
reversed to normal, and `xaxis.scaleanchor`/`scaleratio` plus
`yaxis.constrain` were lost. That produced the two reported symptoms: the
button still said “Unlock Cells” while the heatmap area was 436 × 517
(rectangular cells), and the square-cell toggle's `createHeatmap()` restored
the page's reversed axis and flipped the visible row order.

The relayout now pins `xaxis.autorange=true` and
`yaxis.autorange='reversed'`, and when `squareCellsLocked` is true it also
carries `xaxis.scaleanchor='y'`, `xaxis.scaleratio=1` and
`yaxis.constrain='domain'`. The square-cell button is wired to reapply the
type axis 0/50/200/600 ms after its own handler, so its `createHeatmap()`
cannot drop the type labels. Verified in Chrome on FAFB: locked gives
436 × 436 plot lengths (square cells) with APDN3 still on top; unlocking
returns a 436 × 517 area and “Square Cells”, without changing the row order.
Major ticks were removed (`ticks: ''`), leaving only the boundary minor
ticks; the label toggle still works.

### Render root cause and fix

The custom pages were first generated through `VisualizePath.create_heatmap`,
whose defaults are Greens, an automatic range, a “Synapses” colorbar label and
integer tick formatting. The standalone Jaccard card uses
`report_kit`’s Jaccard style: white→red, zmin 0 / zmax 1, the Jaccard label.
That is why equal A-E values looked sparse/green in the custom pages and
dense/red in the standalone card. The custom heatmaps are now rendered with
`VisConnMatInteractive` directly, using `REPORT_POSITIVE_COLORSCALE`,
zmin=0, zmax=1, `metric_name` = the Jaccard label, and `.1f` colorbar ticks.
The standalone card still uses integer ticks (the backend weight-channel
format); its values and color style are otherwise the same.

### Comparison with the standalone A-E heatmap

The standalone `heatmap_intra_bodyid_overall_jaccard.html` is A-E only
(157 FAFB neurons) and opens on the Ward-clustered order; the custom page adds
APDN3 (169 FAFB neurons) and opens on the type-block order with within-type
clustering. The overlapping A-E values are identical (max |Δ| 0.0). The
standalone report also initializes its own colour range. The extra zeros are
the APDN3 × A-E block, not a data difference.

### Heatmap x labels

DROCAT `d57b830d` changes the VisConnMatInteractive default x tickangle for
multi-label heatmaps from −45° to **−90°**; `ea6c52b7` grows the dynamic
bottom margin (7 px per character, min 160, cap 360) so the vertical labels
are not clipped. The six heatmap pages were regenerated **rendering-only**
(`--stages types,bodyid`); the matrix CSVs and all floor data are unchanged.
Their colorbar ticks use one decimal (`.1f`), e.g. 0.0, 0.2 … 1.0.

## 4. APDN3 + s-CPDN3A-E bodyId vector_v2 (2026-10-20 19:19)

Three new pages mirror section 3 with the **bodyId vector_v2 cosine** from
the 21-type morphology suite
(`morphology_comparison_MCNS_FAFB_BANCv888_5th-LNv_..._20261018_170756`),
subset to the same six labels (171 / 169 / 126 bodyIds). Like the Jaccard
bodyId pages, the bodyIds are **clustered within each type** — here on
vector_v2 (average linkage on 1 − vector_v2). The resulting order is
metric-specific and differs from the Jaccard order (only 8 / 171, 9 / 169 and
4 / 126 bodyIds keep the same position), while the six type blocks stay
contiguous. The matrices have 0 missing pairs, are symmetric, and carry
diagonal 1.

The cosine range is not 0–1, so the ramp is a fixed **−1 … 1** diverging
scale: muted slate `#5B6B7F` at −1, white at 0, the dataset's blended theme
at +1 (`#536CA3` / `#F07310` / `#579128`). Negative values are kept:
21.8% / 6.5% / 13.6% of off-diagonal pairs are negative (min −0.344 / −0.226
/ −0.311; medians 0.196 / 0.323 / 0.297). Colorbar label **“vector_v2
(bodyId)”**, one-decimal ticks; the six type blocks, dotted frames, reversed
y-axis, label toggle and shared 285/305 margins match the Jaccard pages.
Verified in Chrome: 800 × 880 locked gives a **402 × 402** matrix, and the
colorbar shows −1 … 1.

**Side-midline rerun (20:48).** The pages now use the FAFB cache rebuilt with
DROCAT `bc5646c1` (side midpoint 523,665; reflect right) and the
`..._20261020_200714` morphology suite. Six-label L/R means, old → new:
MCNS 0.569 → 0.614, FAFB **0.283 → 0.842**, BANC 0.543 → 0.600. FAFB's
six-label values are now 0.252…1.0 (the old matrix reached −0.226). The new
BANC run stamps the curated soma side into its axis labels; 73 maps by
bodyId back to the Jaccard page's canonical `bodyId_label(native)` labels.
MCNS/BANC also include a cache population/whitener refresh, not only the
midline; see the midline-fix record. The floor/group vector_v2 series were
**not** rerun and remain on the 2026-10-18 matrices.

New deliverables: three
`bodyid_vector_v2_<VOL>_heatmap.html`, three ordered CSVs, three axis-order
CSVs, and `morphology_parameters.json` under
`bodyid_vector_v2_apdn3_cpdn3ae/`. The 20:48 pages were re-scored from the
new morphology suite; no Jaccard page changed. New stage: `vector`; if it is
skipped, the report reads the stored pages and fails if one is missing.

### FAFB zero-spatial correction and row-normalized pages (21:37)

The 20:48 FAFB matrix was inflated by a **cache build-order bug**, not by the
side midline. FAFB has no local skeleton files, so `spatial_bounds()` returned
None while `build()` vectorized the 242 fetched clock trees; their 96-bin
histograms and 8+8 radial/midline profiles were persisted as **all zeros**.
After standardization those zero columns became a constant non-zero vector
for every clock neuron, so histogram/radial/midline cosine was **1.0** for
every pair; only the 12 ellipsoid dims varied. On the same 242 bodyIds:

| check | old cache | zero-spatial cache |
|---|---:|---:|
| shape block standardized mean | 0.424 | 0.424 |
| spatial block standardized mean | 0.456 | 0.904 |
| histogram sub-block cosine | 0.499 | 1.000 |
| radial / midline profile cosine | 0.172 / 0.744 | 1.000 / 1.000 |
| clock rows with all-zero `sh/rp/md` | 0 | 242 |

DROCAT `98baf29` establishes bundle bounds before fetched rows are vectorized,
refuses to persist a row without bounds, and adds a regression test; the
zero-spatial FAFB cache was archived and rebuilt (1,500 rows, whitener cond
9.94). Corrected six-label raw values:

| volume | raw mean | L/R mean | row-z within/cross |
|---|---:|---:|---:|
| MCNS | 0.290 | 0.614 | 1.15 / −0.23 |
| FAFB | **0.237** | **0.423** | 1.19 / −0.26 |
| BANC | 0.351 | 0.600 | 0.99 / −0.23 |

FAFB is now below MCNS/BANC, not above. The row-normalized pages were
regenerated from this corrected matrix: per-neuron z-score against all other
neurons, then symmetrized; same axis order, type frames, margins, fixed −4…4
domain. The raw and row-z pages are both current; the 20:48/21:06 FAFB pages
(0.842) are superseded. Full root cause:
`2026-10-20_type_mapper-vector-v2-zero-spatial-fix/`.

## 5. Color panel seeding (2026-10-20 20:57)

All nine custom heatmap pages (3 × 21-type, 3 × bodyId Jaccard, 3 × bodyId
vector_v2) now open the **COLOR** panel on the ramp actually drawn instead of
the legacy purple two-point defaults. Two-stop pages show white + the
dataset's blended theme and values 0/1; the vector pages check **3-Point
Scale** and show slate / white / blended theme with values −1 / 0 / 1. The
seed is read from `customColorScale` and the provided `zmin`/`zmax`; saved
settings still override it on reload. DROCAT `74519e9` adds
`seedCustomColorPanel()`; two CDP tests cover the two- and three-stop paths
(2 passed). The color-panel change does not alter values or orders.

## Run modes (2026-10-20 01:20)

- **Default** runs `floor`, `types`, `bodyid` and `vector`, then rebuilds the
  report/manifest. Outputs are written in place; the figures folder is never
  wiped, so untouched files keep their bytes.
- **`--stages floor,types,bodyid,vector`** selects only the named stages;
  skipped stages are read from their existing files for the report links.
  The report/manifest always rebuild.
- **`--reuse-floor`** reads the stored filled floor tables and redraws only
  the floor views; it does not run the fill and does not rewrite the four
  floor CSVs.
- Tested: `--stages types` left the floor tables/views and bodyId pages
  untouched; `--stages floor --reuse-floor` left the floor CSVs and the
  heatmaps untouched; `--stages bodyid` left the floor and type pages
  untouched (mtime checks).

## Deliverables

`data/profiling_and_comparison/figures/` (139 MB on disk; 60 tracked files):

- `floor_scatter/` — mean+CI PNG/SVG, raw-draw swarm PNG/SVG, group-mean
  swarm PNG/SVG, group-mean+95% CI PNG/SVG, group-mean violin PNG/SVG,
  `floor_tests_filled.csv` (408 rows), `draw_tests_filled.csv` (4,080 draws),
  `group_tests_filled.csv` (58,080 group rows; 20,814 from repaired draws),
  `group_mean_tests_filled.csv` (408 aggregate rows),
  `group_mean_draws_filled.csv` (4,080 per-draw averages),
  `group_tests_hierarchical.csv` (43,560 group rows; average linkage) and
  the hierarchical violin PNG/SVG;
  `group_tests_nosample.csv` (5,808 group rows; k≤30) and the no-sampling
  violin PNG/SVG;
- `jaccard_21types/` — 3 HTML heatmaps (with the APDN3/l-CPDN3 swap, framed
  six-type block and embedded bodyId expansion) + 3 reordered 21 × 21 CSVs;
- `bodyid_jaccard_apdn3_cpdn3ae/` — 3 HTML heatmaps (8.4–11 MB) + ordered
  matrices, axis orders, `zero_fractions.csv` and
  `profiling_parameters.json`;
- `bodyid_vector_v2_apdn3_cpdn3ae/` — 3 HTML heatmaps (8.5–11 MB) + ordered
  vector_v2 matrices, the per-type axis orders and
  `morphology_parameters.json`;
- `bodyid_vector_v2_rowz_apdn3_cpdn3ae/` — 3 row-normalized HTML heatmaps +
  row-z matrices and axis orders;
- `report.html`, `README.md`, `open_report_in_chrome.command`.

## Gates — all green (18)

Ten draws for every group/volume/method/k in the filled grid; every filled
partition has all groups at least two neurons; the filled group table covers
every group of every draw; the hierarchical table has one row per group per
draw; the no-sampling table has one row per group; the group, group-mean,
spectral, hierarchical and no-sampling violin PNGs are above 50 KB; the 21-type
matrices are 21 × 21 with APDN3 and l-CPDN3 swapped from the documented order
and the frame spans the six APDN3 + s-CPDN3A-E types; the 21-type pages embed
the bodyId-level expansion; the bodyId matrices are the profiling subset and
carry all six labels; the bodyId zero audit covers the four blocks on all
three volumes; the vector_v2 bodyId pages reuse the Jaccard bodyId order and
share one margin pair; every heatmap HTML is above 200 KB and names every
ordered node; report and README present.

## Decisions

- The original floor-test data is not rewritten; the filled grid is a custom
  copy with `filled` flags. The repair is a presentation aid, not a new
  scoring run. Only missing (method, k, draw) cells are recomputed; the
  3,090 existing draws are copied unchanged.
- **No combined run.** The 21-type profiling matrix already contains the
  cross block. The standalone APDN3 / s-CPDN3A-E matrices are numerically
  identical to the profiling subsets (max |Δ| 0.0), so the earlier combined
  run was redundant; it was removed and the bodyId heatmaps are now sliced
  from the profiling matrix.
- The vispath heatmap's weight channel is Jaccard, so the default “Synapse
  Count” label and the ratio toggle were relabeled/removed in the emitted
  HTML. The underlying values are unchanged.
- The bodyId matrix and CSV keep the canonical APDN3 → E order; only the
  y-axis direction is reversed (APDN3 at the top). The label toggle acts on
  the six simplified type labels, leaving the colorbar in place.
- The 80% theme + 20% Jaccard-red blend and the three blended tops are
  recorded in `docs/color_guide.md` (“Custom profiling-figure ramps (73)”).
- `zero_fractions.csv` is written by the script (four blocks × three volumes);
  it is byte-identical to the earlier audit.
- The 21-type display order swaps APDN3 and l-CPDN3 relative to
  `docs/type_order.md` so the framed APDN3 + s-CPDN3A-E block is contiguous;
  the CSV uses the same display order. The frame and the iframe expansion are
  generated by 73; the bodyId page remains the source of the expansion.
- The swarm copy is additive: it reuses the filled draws and the mean grid,
  with s=2 raw points and the existing mean markers; the mean+95% CI copy is
  unchanged. The group-level copy is an audit view: it plots every group mean,
  rings each draw's weakest group and overlays the mean of those minima; the
  main scatter still reports the minimum statistic. The group-mean copy
  averages each draw's k group means, then plots the mean and its 95% CI
  across draws; it is the average-group counterpart. The violin copy uses all
  group means per group (each averaged over the 10 draws; s-CPDN3A-E up to
  k=30), omits the DN2 floor, draws
  the 14-type non-DN3 mean ± 1 SD band in the volume's blended theme colour,
  and marks the mean with the method's marker shape.
- The profiling run's own reports/profiles stay in their live run folder;
  the custom figure folder keeps only the sliced matrices, axis orders,
  `profiling_parameters.json` and the heatmaps.

# 59 — the cohesion census drawn, one figure per dataset

**Date**: 2026-10-13 15:45 → 16:44 (four passes; the last two after `58`'s two-statistic redesign), then
**20:05 → 20:52 — a second design pass on the user's three notes** (colour-separate the two morphology
methods, complete the annotation, and draw the similarity *values* and not only their AUC/means) ·
**Script**: `analysis/59_cohesion_by_dataset_figure.py --stamp all685 --dpi 300` ·
**Output home**: `data/profiling_and_comparison/similarity_statistics/figures/` — inside the same
self-contained subfolder as the tables they draw and the README that explains them, which is itself inside
the data prefix the numbers came from (`AGENTS.md` §3's rule, added on the user's instruction today). Not
in `figures/`, which stays the deck's home |
**DROCAT**: not on the read path (the figure reads `58`'s CSV and the per-neuron matrices `58` names), head recorded `78ffc8e`, **`drocat_dirty: false`** ·
**Grade**: **quotable**.

## Question

The user's follow-up to the census: *"visualize the differences, per-dataset."* `58` answers the
cohesion question in 1,197 rows; a reader needs to see **where** a type fails — which metric, which
volume — without reading a table. The second pass answers the three things the first figure did not:
the two morphology methods were neighbours in one colour scheme with nothing but a column code telling
them apart, the outlined circle on a mean had no entry anywhere explaining it, and every panel reduced
the similarity data to a rank or a mean.

## What is drawn

Four figures, each in 300-dpi PNG beside an editable SVG, each in **three panels**:

* `MCNS.png`, `FAFB.png`, `BANC.png` —
  **A**, the census map: 21 labels × 17 columns (15 connectivity `COS/JAC/RC/RCU/WJAC` × `U/D/O`, then
  `VEC·I` and `NB·I`). **Lightness is the AUC, hue is the similarity definition** — the three ramps are
  built from one CIELAB L* ladder (L* 94 at chance → L* 41 at the cap) with Okabe-Ito hues, so a reader
  comparing a green cell with a blue one is comparing the same number, and the method split is legible
  as colour rather than as a column code. Every marked cell also prints its own delta, in ink chosen
  against that cell's lightness.
  **S**, three distribution panels (connectivity primary, `vector_v2`, NBLAST): x = the label, y = the
  similarity value on that metric's own scale; every within-type pair drawn (2,709-8,439 per volume), the
  within pool's own IQR band and median line, and the between pool as its exact quartiles, 5th-95th
  whisker and median over **all** its pairs plus a seeded subsample of points. The two means are joined,
  so the visible gap is the delta the test is about.
  **K**, the key: the AUC ladder drawn once per hue present, and a legend whose entries are emitted as
  proxy artists by the code that draws them — including the open ring on a mean ("not cohesive after BH")
  that the first figure drew with no explanation anywhere, and the abbreviation block expanding every
  column code, the comparator definition and the test's recipe.
* `cross-dataset.png` — the same three panels for the six ordered pairs: the map, then six distribution
  panels sharing **one** value axis, because all six are `vector_v2` and a quantity's scale must stay
  absolute across a figure split.

## Four encoding decisions, all forced by measurement

1. **AUC, not delta, for the map's quantity.** The five connectivity metrics live on different scales —
   within-minus-between deltas are ~0.1 for jaccard and reach 1.5 for `rank_corr` — so a delta colour map
   would paint one metric's whole column as the others' outliers. AUC is bounded with chance at 0.5, so one
   scale serves every metric.
2. **The scale saturates at 0.85.** The measured census sits at AUC ≈ 0.995 in connectivity (median 0.998
   in the primary cell), so a linear 0.5–1.0 map colours **every** cell the top colour and shows nothing;
   854 of 1,197 cells are above the cap. The cap is printed on the key, stated in the manifest with the
   count of cells that saturate, and shared by all four figures so the datasets compare.
3. **Lightness is the number, hue is the definition** (the user's first note). Splitting the two channels
   is what lets `VEC·I` and `NB·I` separate by colour without inventing a second, incomparable scale: the
   three ramps are generated from one L* series in `build_ramps()`, and the gate re-measures that they are
   the same array. The hues are Okabe-Ito, gated ≥ 0.18 apart from each other and ≥ 0.15 from both mark
   colours, because hue is now the only channel saying which method a column is.
4. **The values are drawn, not just ranked** (the user's second note). An AUC is a rank and a mean is one
   number; `58` measured 17–68 % exact zeros in the overlap family and `rank_corr` pinned near its floor, so
   the S panels put every within-type pair on the page with the between pool's quartiles behind it.

Consequence, and the reason the map's encoding is safe: **significance never rides on colour.** A cell that
fails its BH family is hatched by *which* test failed (`///` rank, `...` delta, `x` both), a cell whose
delta is ≤ 0 gets a red frame, and those marks come from the table's own `q` and `delta` columns. A
saturated cell with a hatch is still legible as a failure.

## One honest compromise: swarm or jitter, per panel

`beeswarm_offsets` (the house packer from `_symmetry_swarm.py`) cannot fan 741 pairs of one label, most of
them tied, inside a 0.57-inch column — the dots would need ~2.5 in of half-width, more area than the column
has. So each panel decides its mode once, from the densest column's tie count, and says so on the panel and
in the manifest: **beeswarm** where the fan fits, **a seeded jittered strip** where it does not, with equal
values coinciding by design. The mode is measured by `_fan_reach()`, a sorted-array window count, rather
than by running the packer to discover it does not fit: that estimate is why the render went from
**11 min 42 s to 14 s**, and it is published per panel as `densest_column_pairs`.

## What the figures show

* The connectivity block is saturated in all three volumes — the visual statement that synaptic profiles
  separate these labels easily (921 of 945 tests cohesive) — and the failures that do appear line up on the
  `·D` downstream columns (20 of the 24), which is a pattern the single-statistic version of this figure
  did not show.
* `VEC·I` carries FAFB's four shape failures, including the single red frame in the whole set:
  `5th-LNv`, intra below inter.
* **`NB·I` is where the story is.** The NBLAST column is a band of blue and hatching across all three
  volumes (cohesive 5/21, 9/21, 11/21) while its neighbour column `VEC·I` on the *same neurons and the
  same labels* is essentially clean — the clearest picture in this repo of a metric result being mistaken
  for a biological one if only one method had been drawn.
* The cross-dataset panel is mostly cohesive; its failures cluster on FAFB→BANC and on the two-member
  labels.
* **What the S panels add.** FAFB's `5th-LNv` shape failure is no longer a single red frame: in the
  `vector_v2` panel its within mean (0.17) sits visibly *below* its between mean (0.27) with the whole
  within swarm underneath it, and in the NBLAST panel the same label reads −0.47 against −0.18 — the two
  methods disagree about the same nine neurons in the same direction, which a mean-only panel could not
  show. The NBLAST panels also disclose what the AUC hides: that method's within-pair values pile up at the
  scale floor (≈ −0.88) for several labels, so a "cohesive" NBLAST call can rest on a floor effect rather
  than on separation — the reason `58` requires both statistics. And the connectivity panels show the
  between pool's IQR sitting near 0.05 while within means reach 0.5-0.7: the synaptic separation is real
  and large, not a rank artefact.

## Provenance of the drawn values

Every pool the S panels draw is read from the `source_matrix` column of the row it illustrates, and all
eight distinct folders that yields are inside the nine the user asked to keep:
`profiling_…_133143` (the custom lane), the three `vector_v2` and three NBLAST `morphology_comparison_*`
folders, and `morph_cross_…_135622`. The ninth kept folder, `profiling_…_135537`, is the tier-0 lane and
**feeds no figure by design** — `58`'s discovery refuses it for per-neuron statistics, and it stays as the
lane-crossing witness beside the custom generation.

## Gates green (eleven)

Every cell of `58`'s table holds exactly the 21 labels; the table is refused outright if it lacks the
two-statistic columns (`q_bh_auc`, `auc_vs_whole_matrix`, `failed_statistic`, `z_delta_in_null_sd`,
`prevalence_*`, `within_median`/`between_median`) — the figure would otherwise be drawing an older,
single-statistic census while claiming otherwise; **every verdict is recomputed from its own q pair and
delta before anything is drawn**; **a failure statistic with no glyph fails the run** rather than drawing
that cell unmarked (the old code did exactly that, silently, via `MARK_STYLE.get`); every `source_matrix`
named by a drawn row still exists; **the pair pools are recomputed from those matrices and must match the
row's published within/between means and medians to 1e-9 and its pair counts exactly**, so a swarm cannot be
drawn over other pairs; every within pair is drawn and the between subsample is the size published on the
panel; the three ramps share one L* ladder and are mutually distant, and distant from both mark colours; no
drawn point reaches past its column, measured in inches, and each panel states whether it fans or jitters;
every drawn hatch and ring is documented in the generated key and every column code is expanded in the
abbreviation block (checked by longest-metric-prefix split, because `WJACO` does not slice as `WJA`+`O`);
one saturating AUC ladder shared by all four figures; every PNG exists and is non-trivial, and the points
each panel claims to draw are the points the tally gated.

## Iteration, by looking at the pixels

Six faults, none of them visible to a numeric gate — which is why the visual check is part of the record:

*first pass (15:45-16:44)*
1. row labels coloured with the plate hues were unreadable (several palette entries are pale) **and** the
   hue swatch, placed in the tick-label gutter, printed on top of the names → labels are drawn by hand in
   black with the swatch beside them;
2. the y-axis title collided with those labels → it rides on the figure, not on the axes.

*second pass (20:05-20:52)*
3. **the map's columns ran right-to-left**: `set_xlim(n-0.5, -0.5)` mirrored the axis against the image, so
   `VEC·I`/`NB·I` landed on the left and the codes read reversed → the flip is gone;
4. the figure's own subtitle printed **through** the top row of the map, and the AUC key's rows came out
   alphabetically (connectivity last) instead of in the map's column order → the map moved down, the titles
   up, and the key now takes the column order as its row order;
5. the glyph legend was clipped at the right edge of a 0.24-wide axes with `ncol=2` → single column, shorter
   labels, a box of its own;
6. the cross panels' six long titles landed on the panel above's label row → the pair name is the whole
   title and the counts/packing statement moved to one two-line note above the panels.

Also caught by reading, not by a gate: the delta text inside marked cells was invisible on saturated cells,
so its colour now follows the cell's lightness.

## Deliverables

`data/profiling_and_comparison/similarity_statistics/figures/{MCNS,FAFB,BANC,cross-dataset}.{png,svg}` +
`figure_manifest.json` (input table digest, the L* ladder and the four ramp hues, the legend and
abbreviation text exactly as drawn, per-panel cell and point censuses, each panel's value range, its
packing mode and measured fan width, and the gates), mirrored to this folder. The figures were first filed
under `figures/type_mapper-clock_cohesion-all685/` and moved into the statistics folder on the user's
"all data should store in the folder" — they sit beside the tables they read now, and the deliverable
is one self-contained force-added folder (§3). The eight same-day passes' superseded manifests are under
`archive/2026-10-13_superseded/141553/records/2026-10-13_cohesion-figure-passes/`; this folder keeps only
the live one.

## Decisions / next steps

- House plot contract reused from `analysis/_symmetry_swarm.py` (Arial, `svg.fonttype='none'`,
  axes-sized layout, PNG + SVG) **and its `beeswarm_offsets` packer is imported, not reimplemented**, so
  this figure's swarm obeys the same geometry as `38`'s page.
- New flags, all deterministic and all recorded in the manifest: `--between-swarm-n` (default 90),
  `--seed`, `--marker`, `--packing`, `--panel {dataset,cross,all}` — the last one is what makes a
  layout iteration a 4-second job instead of a full re-render.
- If the article wants these four on a deck page, that is a `05`/`45`-style compose — a separate
  operation, and it should carry the cap, the hue-means-method statement and the mark legend into the
  page's note line, because a saturated heat map without its legend invites exactly the misreading it is
  meant to prevent.
- The map's dynamic range is a standing limitation, not a bug: with 854 of 1,197 cells above the cap, the
  map separates *weak* cells from *strong* ones but cannot rank the strong ones against each other. If the
  article needs that ranking, it is a different figure (a plot of `z_delta_in_null_sd`, which `58`
  publishes and nothing draws yet).

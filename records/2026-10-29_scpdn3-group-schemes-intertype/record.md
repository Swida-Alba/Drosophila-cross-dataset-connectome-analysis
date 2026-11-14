# 2026-10-29 — s-CPDN3 group-scheme similarity and per-dataset inter-type heatmaps

**Update 2026-10-30:** added the combined-connectivity row and fixed per-metric
y-limits; colours now identify datasets and markers identify schemes; FAFB
vector_v2 moved to the corrected 2026-10-20 morphology suite (see the source
correction below). The three generic `{dataset}_32type_intertype_heatmap.html`
pages were archived; the combined pages now use the dataset blended tops. Both
group-scheme SVGs are PPT-safe real-text exports.

## Question

1. Compare the within-group similarity distributions of Jaccard, rank union, cosine,
   vector_v2 and combined connectivity under (a) the original five s-CPDN3A–E types,
   (b) native types (FAFB uses the exact `additional_type(s)` string), and (c) the
   13 reassigned s-CPDN3 groups.
2. Replace the nine `*_32type_<metric>_intra_heatmap.html` pages with per-dataset
   **bodyId-averaged** Jaccard/rank-union/cosine pages (diagonal = within-type
   bodyId mean), add one combined-connectivity page per dataset, and keep the
   established heatmap style.

## Inputs

- Canonical 32-type tables: `MCNS_validated_245_32types.csv`,
  `FAFB_validated_242_32types.csv`, `BANC_validated_197_32types.csv`.
- Connectivity bodyId matrices: the 2026-10-18 standalone s-CPDN3A–E run
  (`bodyid_similarity_{jaccard,cosine,rank_corr_union}_overall.csv`) for MCNS/FAFB/BANC.
- Morphology bodyId matrix: the **corrected 2026-10-20 suite**
  `morphology_comparison_MCNS_FAFB_BANCv888_5th-LNv_…_20261020_212314/intra_dataset/<volume>/bodyid_level/bodyid_similarity_vector_v2.csv`
  (see the source correction below).
- FAFB native labels: `neuron_index.parquet` → exact `additional_type(s)`.
- Full-clock bodyId matrices for the type averages:
  `data/profiling_and_comparison/profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261018_170625/intra_dataset/{volume}/results/bodyid_similarity_{jaccard,cosine,rank_corr_union}_overall.csv`
  (245 / 242 / 198 cells; BANC filtered to the canonical 197).

## vector_v2 source correction (FAFB)

The earlier figure used `bodyid_vector_v2_apdn3_cpdn3ae/FAFB_bodyid_vector_v2_ordered.csv`,
which is the 2026-10-21 clock-midline suite (`…_20261021_161936`, 531,828 nm
override). Its FAFB values are too high for this comparison. Records:

- `records/2026-10-20_type_mapper-vector-v2-zero-spatial-fix/record.md` — the
  original inflation: FAFB bundle rows were vectorized before bounds existed,
  so every spatial feature was zero and cosine contributed 1.0 (old mean
  0.655/0.842). DROCAT `98baf29` fixed the bounds order; the corrected cache
  gave FAFB raw mean 0.237 and L/R 0.423, **below** MCNS/BANC.
- `records/2026-10-20_type_mapper-vector-v2-midline-fix/record.md` — the
  side-estimated plane and cache v7 used by the corrected 2026-10-20 suite.
- `records/2026-10-21_type_mapper-morphology-clock-comparison-clock_midline_v8_v2/record.md`
  — the later 531,828 nm override suite that raised FAFB again (APDN3 0.373 → 0.591).
- DROCAT `466f3388` (2026-10-22), *apply the V2 midline override consistently*:
  before it, rows from the previous plane were reused and on-demand rows skipped
  the explicit reflect side. The 2026-10-21 suite predates this fix; no
  clock-production record covers it.

Measured on the same 242 FAFB clock cells: the overall matrix mean is 0.170 on
the corrected 2026-10-20 suite and 0.412 on the 2026-10-21 suite; s-CPDN3 pair
means are 0.514 vs 0.722. Same-side similarity — invariant to the midline plane
— is 0.573 vs 0.754, so the 2026-10-21 increase is not the plane alone. MCNS and
BANC matrices are identical between the suites (max |Δ| = 0). This record
therefore uses the corrected 2026-10-20 matrix; FAFB group means (5 broad /
native / 13) move from .700/.792/.758 to .468/.585/.554, while MCNS/BANC keep
.515/.653/.637 and .575/.606/.605.

## Results — similarity distributions

Figure: `figures/sCPDN3_group_schemes/sCPDN3_group_scheme_similarity_violin.{png,svg}`
(5 metric rows × 3 dataset columns; each panel has one violin + swarm per scheme).
Each point is one group’s **intra-type** value: the mean over distinct within-group
bodyId pairs — the diagonal of the bodyId-averaged heatmap. The figure therefore has
5 / native-count / 13 points per scheme, not one point per bodyId pair. The combined
row is `(Jaccard + (rank_union + 1)/2 + cosine)/3` at the bodyId level, averaged by
the same rule. Colour identifies the dataset (MCNS `#536CA3`, FAFB `#F07310`,
BANC `#579128`); marker identifies the scheme (circle = 5 broad A–E, square =
native types, triangle = 13 reassigned). The pair-level copy uses the same
dataset colours and scheme markers on its medians. Both SVGs keep every label
as a real Arial `<text>` object (`svg.fonttype='none'`) and regroup axis tick
marks with their spines (PPT-safe), following
`analysis/124_hierarchical_violin_cosine.py` →
`analysis/73_custom_figures.py::_plot_group_violin_seaborn`; layout is unchanged.

- Every metric rises from the five broad groups to the 13 reassigned groups in
  every dataset. Mean intra-type Jaccard (5 broad → 13): MCNS .176 → .301,
  FAFB .178 → .288, BANC .103 → .132. Cosine: .300 → .551, .313 → .681,
  .237 → .328. Vector_v2: .515 → .637, .468 → .554, .575 → .605. Combined:
  .258 → .439, .265 → .431, .187 → .236.
- Native types are the finest scheme (MCNS 20, FAFB 27 exact alternative strings,
  BANC 22 groups); their means are usually above the 13-group values
  (e.g. FAFB Jaccard .364 vs .288; MCNS cosine .664 vs .551; combined MCNS .522
  vs .439, FAFB .544 vs .431). Native labels carry the total native-type count;
  points appear only for groups with at least two cells (BANC 18/22 native types,
  12/13 reassigned groups).
- rank union is signed and mostly negative for the broad groups; the 13-group
  scheme shifts it upward (MCNS −.406 → −.070, FAFB −.391 → −.082,
  BANC −.516 → −.408).
- BANC d3 is a singleton and has no diagonal value; groups with fewer than two
  cells are omitted from the violins.

Diagonal/group values and summary:

- `figures/sCPDN3_group_schemes/sCPDN3_group_scheme_diagonal.csv`
- `figures/sCPDN3_group_schemes/sCPDN3_group_scheme_diagonal_summary.csv`
- Pair-level audit (all within-group bodyId pairs, not the figure):
  `sCPDN3_group_scheme_pairs.csv` / `sCPDN3_group_scheme_summary.csv`
- `figures/sCPDN3_group_schemes/README.md`

## Results — inter-type heatmaps

Twelve pages replace the nine old intra pages (nine metric pages + three combined pages):

- `{dataset}_32type_{jaccard,rank_union,cosine,combined}_intertype_heatmap.html`
  for MCNS/FAFB/BANC. Type cells are bodyId averages: off-diagonal = mean over all
  cross-type bodyId pairs; diagonal = mean over distinct within-type bodyId pairs
  (shown). This matches the UI Similarity > Connectivity backend.
- New bodyId-averaged matrices
  `similarity/{dataset}_32type_{metric}_intertype_mean.csv` including
  `..._combined_intertype_mean.csv`; the old pooled-profile `*_intra_mean.csv`
  files remain as provenance.
- The old `*_intra_heatmap.html` pages moved to
  `archive/2026-10-29_intra-to-intertype/figures/`; the old
  `*_intra_mean.csv` matrices remain as provenance.
- `figures/32type_metric_heatmaps_README.md` and
  `32type_metric_heatmaps_manifest.json` updated; global inter pages untouched.
- Combined connectivity pages: `{dataset}_32type_combined_intertype_heatmap.html`
  and `similarity/{dataset}_32type_combined_intertype_mean.csv`; the combined
  score is (Jaccard + (rank_union + 1)/2 + cosine)/3 at the bodyId level, then
  averaged by type with the same diagonal rule. The ramps are white → the
  dataset blended top (MCNS `#536CA3`, FAFB `#F07310`, BANC `#579128`), matching
  the bodyId combined heatmaps.
- The earlier generic `{dataset}_32type_intertype_heatmap.html` pages (combined
  similarity, not bodyId-averaged) were removed from `figures/` and archived at
  `archive/2026-10-30_generic-intertype-pages/figures/`; their manifest now
  points to the archive.
- Pair-level copy: `figures/sCPDN3_group_schemes/sCPDN3_group_scheme_pairs_violin.{png,svg}`
  with `sCPDN3_group_scheme_pairs_copy.csv` (combined rows included); dataset
  colours, scheme markers on the medians, axis width 2/3, violin face alpha 0.4.
  The intra-type figure uses the same colour/marker scheme and alpha 0.4.

## Gates

- Group-scheme figures: all five metrics × three schemes × three datasets present;
  pair counts 2,566/724/971 (MCNS), 2,465/516/947 (FAFB), 1,424/419/537 (BANC).
  The intra-type figure uses Jaccard 0…0.6, rank union −1…1, cosine 0…1,
  vector_v2 0…1 and combined 0…0.8. The pair-level copy keeps the wider limits
  (Jaccard/cosine −0.05…1, rank union −1…1, vector_v2 −0.2…1, combined 0…1)
  because its all-pairs Jaccard tail reaches about 0.74.
- vector_v2 uses the corrected 2026-10-20 suite for all three volumes; MCNS/BANC
  are bit-identical to the previous source, FAFB is corrected.
- Colour = dataset, marker = scheme in both figures.
- Twelve intertype pages (nine metric + three combined): 32 labels on both axes, bodyId-averaged diagonal shown, each >5 MB.
- Old nine intra HTML files absent from `figures/` and present in the archive.
- Generic intertype pages absent from `figures/` and present in
  `archive/2026-10-30_generic-intertype-pages/figures/`.
- Combined pages use white → dataset blended top; both scheme SVGs keep real
  Arial text and regrouped axis ticks (PPT-safe).
- Global inter-dataset metric pages unchanged.

## Caveats

- The intra-type figure plots one diagonal value per group; the pair-level copy
  (`sCPDN3_group_scheme_pairs_copy.csv`) pools all within-group cell pairs instead.
- Pair-level vector_v2 has a lower tail from FAFB cross-side pairs (mean .464 vs
  .573 same-side; 10.8% below 0.2 vs 3.0%) and a few marginal cells: MCNS
  67273/78467/80517 (weak-tail D cells, within-group means .27–.30), BANC
  720575941551308916 (CB2901, 133-node skeleton) and 720575941658994768. The
  intra-type group means (.42–.83) are the appropriate summary; the tail is not clipped.
- The 2026-10-21 matrix would raise the FAFB pair median .530 → .748 and cut
  pairs below 0.2 from 7.2% to 0.3%, but also raises FAFB same-side .573 → .754
  and the overall mean .170 → .412; it is not used here.
- vector_v2 here is the corrected 2026-10-20 suite, not the 2026-10-21
  override generation; see the source-correction section.
- FAFB native types use the exact `additional_type(s)` string, so comma-separated
  multi-name alternatives are distinct groups; flattening them would change the
  native scheme.
- Rank union is signed; the combined score rescales it to 0…1 before averaging.
- BANC connectivity is reference only.

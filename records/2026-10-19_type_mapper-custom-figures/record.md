# 73 — custom figures: filled floor scatter, 21-type heatmaps, APDN3 + s-CPDN3A-E bodyId heatmaps

**Date**: 2026-10-19 17:34 → 17:50 · **Script**:
`analysis/73_custom_figures.py` ·
**DROCAT**: `fb6feabeb9dedd149b683fb3cf0a962eae59033f` on `v4.5.0`,
**`drocat_dirty: false`**.

## Question

Create `data/profiling_and_comparison/figures/` with custom versions of the
floor scatter, the 21-type Jaccard heatmaps, and the bodyId Jaccard heatmaps
of APDN3 + s-CPDN3A-E.

## 1. Floor scatter — all methods at every k

The floor tests are the existing APDN3 / s-CPDN3A-E comparison matrices in
`standalone_type_comparisons/connectivity`; their 21-type profiling subsets
are numerically identical (max |Δ| 0.0). The original scatter had gaps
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
APDN3 and `s=10` for s-CPDN3A-E, and the s-CPDN3A-E ylim −0.02…0.30. Both PNG
and the PPT-safe editable SVG are stored.

## 2. 21-type Jaccard — type average of bodyIds

Per volume the 21 × 21 `type_avg_bodyid_similarity_jaccard_overall.csv` was
reordered to `docs/type_order.md` on both axes (the documented plate order),
with **no clustering** (`init_clustered=False`). Three vispath heatmaps are
stored, plus the reordered matrices. The vispath weight channel was relabeled
**“Jaccard (type-average bodyIds)”** and the meaningless ratio option was
removed; the backend still renders the heatmap.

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
the page opens on the custom “Original” order, and the backend's clustered
toggle remains available. Three vispath heatmaps and the ordered matrices /
axis-order tables are stored. The weight channel is labeled **“Jaccard
(bodyId)”**.

## Deliverables

`data/profiling_and_comparison/figures/` (92 MB on disk; 23 tracked files):

- `floor_scatter/` — PNG, SVG, `floor_tests_filled.csv` (408 rows),
  `draw_tests_filled.csv` (4,080 draws);
- `jaccard_21types/` — 3 × 5.1 MB HTML heatmaps + 3 reordered 21 × 21 CSVs;
- `bodyid_jaccard_apdn3_cpdn3ae/` — 3 HTML heatmaps (8.5–11 MB) + ordered
  matrices, axis orders and `profiling_parameters.json`;
- `report.html`, `README.md`, `open_report_in_chrome.command`.

## Gates — all green (6)

Ten draws for every group/volume/method/k in the filled grid; every filled
partition has all groups at least two neurons; the 21-type matrices are
21 × 21 in `docs/type_order.md` order; the bodyId matrices are the profiling subset and carry all six
labels; every heatmap HTML is above 200 KB and names every ordered node;
report and README present.

## Decisions

- The original floor-test data is not rewritten; the filled grid is a custom
  copy with `filled` flags. The repair is a presentation aid, not a new
  scoring run.
- **No combined run.** The 21-type profiling matrix already contains the
  cross block. The standalone APDN3 / s-CPDN3A-E matrices are numerically
  identical to the profiling subsets (max |Δ| 0.0), so the earlier combined
  run was redundant; it was removed and the bodyId heatmaps are now sliced
  from the profiling matrix.
- The vispath heatmap's weight channel is Jaccard, so the default “Synapse
  Count” label and the ratio toggle were relabeled/removed in the emitted
  HTML. The underlying values are unchanged.
- The profiling run's own reports/profiles stay in their live run folder;
  the custom figure folder keeps only the sliced matrices, axis orders,
  `profiling_parameters.json` and the heatmaps.

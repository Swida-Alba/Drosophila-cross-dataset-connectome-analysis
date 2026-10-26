# 2026-10-27 — pan-clock and s-CPDN3 partner-bodyId histograms (bodyId variant)

## Question

Plot the upstream and downstream partner counts of the clock neurons from
their original connectivity profiles, once for the whole clock population and
once for the 12 s-CPDN3 subtypes, using the dataset colours of the heatmaps.
The count is a count of distinct raw partner **bodyIds**, not mapped partner
types. Also combine the two directions per neuron by average, minimum and sum.
This variant is stored under `bodyid/`; the type-count variant is `162` in the
parent folder.

## Method

`161_clock_partner_count_histograms.py` reads the original per-neuron profiles
in
`data/profiling_and_comparison/profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261018_170625/profiles/<dataset>/individual/`
to select the annotated clock cells and confirm the profile type fields. It
then counts distinct partner bodyIds from the raw dataset cache
(`cache/<dataset>/connections.parquet`) at the profile's ≥3-synapse threshold:
for each clock bodyId, the number of unique `bodyId_pre` with
`bodyId_post = cell` (upstream) and unique `bodyId_post` with
`bodyId_pre = cell` (downstream). This bypasses both the profile's top-k
bodyId cap and the type aggregation.

Scopes:

- **Pan-clock** — every bodyId in `{MCNS,FAFB,BANC}_validated_*_31types.csv`
  that has a profile: n = 245 / 242 / 197. BANC's annotated CB3767 cell has no
  profile.
- **s-CPDN3** — bodyIds whose `type31` starts with `s-CPDN3` (the 12 subtypes):
  n = 159 / 157 / 114.

Five figures per scope, with MCNS / FAFB / BANC stacked as rows:

- **direction** — 3 × 2 grid, rows MCNS / FAFB / BANC and columns input
  (upstream) / output (downstream);
- **average** — 3 × 1, `(input + output) / 2`;
- **minimum** — 3 × 1, `min(input, output)`;
- **sum** — 3 × 1, `input + output`.

All bodyId counts use 5-count bins.

Bars use the connectivity-heatmap blended dataset hues (80% dataset theme +
20% Jaccard red, linear RGB): MCNS `#536CA3`, FAFB `#F07310`, BANC `#579128`.
Bar faces use alpha 0.6; the black edges are fully opaque (RGBA, not a global
bar alpha). Bars are contiguous, the background is grid-free. Each panel title
reports the mean; a dotted black line marks the ≤5 bodyId boundary. Neither a
median nor a mean line is drawn. PNG is 240 dpi; SVG keeps editable text
(`svg.fonttype="none"`).

## Result

Direction means (input / output) with ≤5 counts:

| scope | MCNS | FAFB | BANC |
|---|---|---|---|
| pan-clock | 51.7 / 48.1 (≤5: 0 / 0) | 35.3 / 38.1 (3 / 3) | 22.5 / 50.2 (20 / 11) |
| s-CPDN3 | 39.3 / 31.1 (0 / 0) | 24.8 / 17.2 (3 / 3) | 14.5 / 21.2 (19 / 11) |

Metric means (average / minimum / sum) with ≤5 counts:

| scope | MCNS | FAFB | BANC |
|---|---|---|---|
| pan-clock | 49.9 / 40.1 / 99.8 (≤5: 0 / 0 / 0) | 36.7 / 27.4 / 73.4 (0 / 6 / 0) | 36.4 / 21.3 / 72.8 (6 / 26 / 3) |
| s-CPDN3 | 35.2 / 27.5 / 70.4 (0 / 0 / 0) | 21.0 / 16.0 / 42.0 (0 / 6 / 0) | 17.8 / 12.6 / 35.6 (6 / 25 / 3) |

Pan-clock maxima: MCNS 175/229, FAFB 116/280, BANC 79/270 (input/output);
s-CPDN3 80/71, 61/38, 40/81. The distributions are broad, with MCNS shifted
right and BANC shifted left; BANC output is right-shifted relative to its
input, and the minimum is shifted left of the average.

Files under `data/clock_validated_31types/figures/partner_count_histograms/bodyid/`:

- `pan_clock_partner_count_histograms.{png,svg}`
- `sCPDN3_partner_count_histograms.{png,svg}`
- `pan_clock_average_partner_count_histograms.{png,svg}`
- `sCPDN3_average_partner_count_histograms.{png,svg}`
- `pan_clock_min_partner_count_histograms.{png,svg}`
- `sCPDN3_min_partner_count_histograms.{png,svg}`
- `pan_clock_sum_partner_count_histograms.{png,svg}`
- `sCPDN3_sum_partner_count_histograms.{png,svg}`
- `pan_clock_partner_count_bins.csv`
- `sCPDN3_partner_count_bins.csv`
- `pan_clock_metric_partner_count_bins.csv`
- `sCPDN3_metric_partner_count_bins.csv`
- `partner_count_histograms_README.md`

## Gates — all green

- Per-panel bin counts sum to n (245/242/197; 159/157/114).
- Every selected cell has a profile and its profile type counts agree with
  `unique_types_*`.
- No raw count lies outside its figure's bins; all bins are 5 counts wide.
- The raw connection caches exist for all three datasets.
- Eight figures written; each PNG > 100 KB.

## Caveats

- The raw cache is filtered at ≥3 synapses, the profile threshold; it is not
  an all-synapse count.
- Some profiles carry `connectivity_status=incomplete`; the raw cache may
  undercount those cells relative to an API-supplemented profile.
- BANC CB3767 has no profile, so pan BANC is 197 of 198 annotated cells.
- The s-CPDN3 scope is a subset of the pan-clock scope.
- Bins are `[0, 5)`, `[5, 10)`, …; the dotted line at 5 is the low-count
  boundary, and the title's ≤5 count is computed from the raw values.

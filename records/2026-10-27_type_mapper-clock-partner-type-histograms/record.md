# 2026-10-27 — pan-clock and s-CPDN3 partner-type histograms

## Question

Plot the upstream and downstream partner counts of the clock neurons from
their original connectivity profiles, once for the whole clock population and
once for the 12 s-CPDN3 subtypes, using the dataset colours of the heatmaps.
This is the **type-count** variant: a partner is a mapped partner type. The
raw-bodyId variant is `161`, stored under `bodyid/`.

## Method

`162_clock_partner_type_count_histograms.py` reads the original per-neuron
profiles in
`data/profiling_and_comparison/profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261018_170625/profiles/<dataset>/individual/`
and counts the keys of `upstream_partners` / `downstream_partners`. The profile
partner set is top-25 bodyIds per direction mapped to types at ≥3 synapses; the
count is the number of distinct mapped types. The dict lengths are validated
against `unique_types_upstream` / `unique_types_downstream`.

Scopes:

- **Pan-clock** — every bodyId in `{MCNS,FAFB,BANC}_validated_*_31types.csv`
  that has a profile: n = 245 / 242 / 197. BANC's CB3767 cell has no profile.
- **s-CPDN3** — bodyIds whose `type31` starts with `s-CPDN3`: n = 159 / 157 /
  114.

Five figures per scope, with MCNS / FAFB / BANC stacked as rows:

- **direction** — 3 × 2 grid, rows MCNS / FAFB / BANC and columns input
  (upstream) / output (downstream);
- **average** — 3 × 1, `(input + output) / 2`;
- **minimum** — 3 × 1, `min(input, output)`;
- **sum** — 3 × 1, `input + output`, x 0–50.

Type counts use 1-wide bins (average 0.5-wide).

Bars use the connectivity-heatmap blended dataset hues (80% dataset theme +
20% Jaccard red): MCNS `#536CA3`, FAFB `#F07310`, BANC `#579128`. Bar faces
use alpha 0.6; the black edges are fully opaque (RGBA, not a global bar
alpha). Bars are contiguous, the background is grid-free. Each panel title
reports the mean; a dotted black line marks ≤5 types. Neither a median nor a
mean line is drawn. PNG is 240 dpi; SVG keeps editable text.

## Result

Direction means (input / output) with ≤5 counts:

| scope | MCNS | FAFB | BANC |
|---|---|---|---|
| pan-clock | 16.4 / 15.4 (≤5: 0 / 0) | 14.9 / 12.9 (8 / 10) | 11.6 / 11.0 (34 / 51) |
| s-CPDN3 | 16.9 / 16.2 (0 / 0) | 14.5 / 12.0 (6 / 8) | 10.0 / 7.8 (26 / 42) |

Metric means (average / minimum / sum) with ≤5 counts:

| scope | MCNS | FAFB | BANC |
|---|---|---|---|
| pan-clock | 15.9 / 14.4 / 31.8 (≤5: 0 / 3 / 0) | 13.9 / 11.6 / 27.7 (0 / 18 / 0) | 11.3 / 9.1 / 22.6 (29 / 66 / 8) |
| s-CPDN3 | 16.6 / 15.1 / 33.1 (0 / 0 / 0) | 13.3 / 10.8 / 26.5 (0 / 14 / 0) | 8.9 / 6.6 / 17.7 (24 / 54 / 8) |

Files under `data/clock_validated_31types/figures/partner_count_histograms/`:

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
- Every profile's dict length equals its declared unique-type count.
- Bin-weighted means equal the profile means and the ≤5 bin sums equal the
  observed ≤5 counts for input, output, average, minimum and sum.
- Bins cover 0–25 (sum 0–50); no value exceeds the cap.
- Eight figures written; each PNG > 100 KB.

## Caveats

- The profile partner set is capped at the top-25 bodyIds per direction, so
  the type count is not the raw number of connected cells; the raw-bodyId
  variant under `bodyid/` gives that.
- BANC CB3767 has no profile, so pan BANC is 197 of 198 annotated cells.
- The s-CPDN3 scope is a subset of the pan-clock scope.
- Average values are half-integers, hence the 0.5-wide bins; all other type
  counts use 1-wide bins.

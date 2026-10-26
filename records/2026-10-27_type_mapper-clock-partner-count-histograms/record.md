# 2026-10-27 — pan-clock and s-CPDN3 partner-count histograms

## Question

Plot the upstream and downstream partner counts of the clock neurons from
their original connectivity profiles, once for the whole clock population and
once for the 12 s-CPDN3 subtypes, using the dataset colours of the heatmaps.
Also combine the two directions per neuron by average, minimum and sum.

## Method

`161_clock_partner_count_histograms.py` reads the original per-neuron profiles
in
`data/profiling_and_comparison/profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261018_170625/profiles/<dataset>/individual/`
and, for every annotated clock bodyId with a profile, counts the keys of
`upstream_partners` and `downstream_partners`. The profile partner set is the
existing one: top-25 bodyIds per direction mapped to types at ≥3 synapses. The
counts are validated against `unique_types_upstream` / `unique_types_downstream`
(dict length must match); any mismatch aborts.

Scopes:

- **Pan-clock** — every bodyId in `{MCNS,FAFB,BANC}_validated_*_31types.csv`
  that has a profile: n = 245 / 242 / 197. BANC's annotated CB3767 cell has no
  profile.
- **s-CPDN3** — bodyIds whose `type31` starts with `s-CPDN3` (the 12 subtypes):
  n = 159 / 157 / 114.

Five figures per scope, all with columns MCNS / FAFB / BANC:

- **direction** — 2 × 3 grid, rows input (upstream) / output (downstream);
- **average** — 1 × 3, `(input + output) / 2`, 0.5-wide bins;
- **minimum** — 1 × 3, `min(input, output)`, 1-wide bins;
- **sum** — 1 × 3, `input + output`, 1-wide bins on a 0–50 axis.

Bars use the connectivity-heatmap blended dataset hues (80% dataset theme +
20% Jaccard red, linear RGB): MCNS `#536CA3`, FAFB `#F07310`, BANC `#579128`;
alpha 0.6, black edges, contiguous bars. The background is grid-free. Each
panel title reports the mean; a dotted black line marks ≤5 partner types;
input/output shares y per row, each metric figure shares y across datasets.
PNG is 240 dpi; SVG keeps editable text (`svg.fonttype="none"`). Neither the
median nor a mean line is drawn.

Revised the same day on request: the average and minimum views are now
separate one-row files, a sum view was added, and the vertical mean line was
removed (the mean stays in the panel titles).

## Result

Direction means (input / output) with ≤5 counts:

| scope | MCNS | FAFB | BANC |
|---|---|---|---|
| pan-clock | 16.4 / 15.4 (≤5: 0 / 3) | 14.9 / 12.9 (8 / 10) | 11.6 / 11.0 (34 / 51) |
| s-CPDN3 | 16.9 / 16.2 (0 / 0) | 14.5 / 12.0 (6 / 8) | 10.0 / 7.8 (26 / 42) |

Metric means (average / minimum / sum) with ≤5 counts:

| scope | MCNS | FAFB | BANC |
|---|---|---|---|
| pan-clock | 15.9 / 14.4 / 31.8 (≤5: 0 / 3 / 0) | 13.9 / 11.6 / 27.7 (0 / 18 / 0) | 11.3 / 9.1 / 22.6 (29 / 66 / 8) |
| s-CPDN3 | 16.6 / 15.1 / 33.1 (0 / 0 / 0) | 13.3 / 10.8 / 26.5 (0 / 14 / 0) | 8.9 / 6.6 / 17.7 (24 / 54 / 8) |

MCNS and FAFB are unimodal and near the profile cap; BANC is broader and
flatter with a visible low tail. In FAFB and BANC the output distribution is
shifted left relative to the input, and the minimum is shifted left of the
average.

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

- Per-panel bin counts sum to n (245/242/197; 159/157/114), including the
  average/min/sum histograms.
- Every profile's dict length equals its declared unique-type count.
- Bin-weighted means equal the observed means and the ≤5 bin sums equal the
  observed ≤5 counts, for input, output, average, minimum and sum.
- Bins cover the metric ranges (0–25; sum 0–50); no value exceeds the cap.
- Eight figures written; each PNG > 100 KB.

## Caveats

- The profile partner set is capped at the top-25 bodyIds per direction, so
  each direction caps at 25 and the sum at 50; "partner count" means distinct
  mapped types among those 25 per direction, not every synaptic partner.
- For the sum figure the ≤5 line means ≤5 total across both directions, not
  ≤5 per direction; it is not comparable to the direction panels' ≤5 line.
- BANC profiles yield fewer distinct partner types than MCNS/FAFB; this is a
  property of the BANC profiles/annotation, not a different counting rule.
- The s-CPDN3 scope is a subset of the pan-clock scope; the figures are not
  independent samples.
- The average is a half-integer quantity, so its histogram uses 0.5-wide bins;
  minimum, sum and direction histograms use 1-wide bins.

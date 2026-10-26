# 2026-10-27 — pan-clock and s-CPDN3 partner-count histograms

## Question

Plot the upstream and downstream partner counts of the clock neurons from
their original connectivity profiles, once for the whole clock population and
once for the 12 s-CPDN3 subtypes, using the dataset colours of the heatmaps.
Also combine the two directions per neuron by average and by minimum.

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

Four figures per scope pair, all 2 × 3 grids with columns MCNS / FAFB / BANC:

- **direction** — rows input (upstream) / output (downstream);
- **combined** — rows average `(input + output) / 2` (0.5-wide bins) and
  minimum `min(input, output)` (1-wide bins).

Bars use the connectivity-heatmap blended dataset hues (80% dataset theme +
20% Jaccard red, linear RGB): MCNS `#536CA3`, FAFB `#F07310`, BANC `#579128`;
alpha 0.6, black edges, contiguous bars. The background is grid-free. A dashed
dark-red line marks the mean and a dotted black line marks ≤5 partner types;
shared y per row, x covering 0–25 (the profile cap). PNG is 240 dpi; SVG keeps
editable text (`svg.fonttype="none"`). The median is not drawn or annotated.

Revised the same day on request: removed the median annotation, added the
combined average/min figures and their bin tables, and kept the blended-hue
styling in `figures/partner_count_histograms/`.

## Result

Direction means (input / output) with ≤5 counts:

| scope | MCNS | FAFB | BANC |
|---|---|---|---|
| pan-clock | 16.4 / 15.4 (≤5: 0 / 3) | 14.9 / 12.9 (8 / 10) | 11.6 / 11.0 (34 / 51) |
| s-CPDN3 | 16.9 / 16.2 (0 / 0) | 14.5 / 12.0 (6 / 8) | 10.0 / 7.8 (26 / 42) |

Combined means (average / minimum) with ≤5 counts:

| scope | MCNS | FAFB | BANC |
|---|---|---|---|
| pan-clock | 15.9 / 14.4 (≤5: 0 / 3) | 13.9 / 11.6 (0 / 18) | 11.3 / 9.1 (29 / 66) |
| s-CPDN3 | 16.6 / 15.1 (0 / 0) | 13.3 / 10.8 (0 / 14) | 8.9 / 6.6 (24 / 54) |

MCNS and FAFB are unimodal and near the profile cap; BANC is broader and
flatter with a visible low tail. In FAFB and BANC the output distribution is
shifted left relative to the input, and the minimum is shifted left of the
average.

Files under `data/clock_validated_31types/figures/partner_count_histograms/`:

- `pan_clock_partner_count_histograms.{png,svg}`
- `sCPDN3_partner_count_histograms.{png,svg}`
- `pan_clock_combined_partner_count_histograms.{png,svg}`
- `sCPDN3_combined_partner_count_histograms.{png,svg}`
- `pan_clock_partner_count_bins.csv`
- `sCPDN3_partner_count_bins.csv`
- `pan_clock_combined_partner_count_bins.csv`
- `sCPDN3_combined_partner_count_bins.csv`
- `partner_count_histograms_README.md`

## Gates — all green

- Per-panel bin counts sum to n (245/242/197; 159/157/114), including the
  combined average/min histograms.
- Every profile's dict length equals its declared unique-type count.
- Bin-weighted means equal the observed means and the ≤5 bin sums equal the
  observed ≤5 counts, for input, output, average and minimum.
- Bins cover 0–25 in every panel; no value exceeds the cap.
- Eight figures written; each PNG > 100 KB.

## Caveats

- The profile partner set is capped at the top-25 bodyIds per direction, so
  25 is a hard ceiling and "partner count" means distinct mapped types among
  those 25, not every synaptic partner.
- BANC profiles yield fewer distinct partner types than MCNS/FAFB; this is a
  property of the BANC profiles/annotation, not a different counting rule.
- The s-CPDN3 scope is a subset of the pan-clock scope; the figures are not
  independent samples.
- The average is a half-integer quantity, so its histogram uses 0.5-wide bins;
  the minimum and the direction histograms use 1-wide bins. The ≤5 line sits
  at the upper edge of the last included bin in each case.

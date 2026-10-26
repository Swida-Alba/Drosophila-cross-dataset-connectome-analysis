# 2026-10-27 — pan-clock and s-CPDN3 partner-count histograms

## Question

Plot the upstream and downstream partner counts of the clock neurons from
their original connectivity profiles, once for the whole clock population and
once for the 12 s-CPDN3 subtypes, using the dataset colours of the heatmaps.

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

Each figure is a 2 × 3 grid: rows input (upstream) / output (downstream),
columns MCNS / FAFB / BANC. Bars use the connectivity-heatmap blended dataset
hues (80% dataset theme + 20% Jaccard red, linear RGB): MCNS `#536CA3`, FAFB
`#F07310`, BANC `#579128`; alpha 0.6, black edges, width 1.0 so bars touch.
The background is grid-free. A dashed dark-red line marks the mean and a
dotted black line marks ≤5 partner types; shared y per row, bins 0–25 (the
profile cap). PNG is 240 dpi; SVG keeps editable text (`svg.fonttype="none"`).

Revised the same day on request: added the input/output mean and ≤5 lines,
removed the grid, switched from the raw theme hues to the blended heatmap
hues, and moved everything into `figures/partner_count_histograms/`.

## Result

Mean / median (input / output), with ≤5 counts:

| scope | MCNS | FAFB | BANC |
|---|---|---|---|
| pan-clock | 16.4 / 17 · 15.4 / 16 (≤5: 0 / 3) | 14.9 / 15.5 · 12.9 / 12 (8 / 10) | 11.6 / 11 · 11.0 / 10 (34 / 51) |
| s-CPDN3 | 16.9 / 17 · 16.2 / 17 (0 / 0) | 14.5 / 15 · 12.0 / 11 (6 / 8) | 10.0 / 10 · 7.8 / 7 (26 / 42) |

Observed maxima: pan MCNS 23/24, FAFB 22/25, BANC 23/24; s-CPDN3 MCNS
23/23, FAFB 22/25, BANC 22/22. MCNS and FAFB are unimodal and near the
profile cap; BANC is broader and flatter with a visible low tail. In FAFB and
BANC the output distribution is shifted left relative to the input.

Files under `data/clock_validated_31types/figures/partner_count_histograms/`:

- `pan_clock_partner_count_histograms.{png,svg}`
- `sCPDN3_partner_count_histograms.{png,svg}`
- `pan_clock_partner_count_bins.csv`
- `sCPDN3_partner_count_bins.csv`
- `partner_count_histograms_README.md`

## Gates — all green

- Per-panel bin counts sum to n (245/242/197; 159/157/114).
- Every profile's dict length equals its declared unique-type count.
- Bin-weighted means equal the profile means and the ≤5 bin sums equal the
  observed ≤5 counts.
- Bins cover 0–25 in all 12 panels; no value exceeds the cap.
- Four figure files written; each PNG > 100 KB.

## Caveats

- The profile partner set is capped at the top-25 bodyIds per direction, so
  25 is a hard ceiling and "partner count" means distinct mapped types among
  those 25, not every synaptic partner.
- BANC profiles yield fewer distinct partner types than MCNS/FAFB; this is a
  property of the BANC profiles/annotation, not a different counting rule.
- The s-CPDN3 scope is a subset of the pan-clock scope; the two figures are
  not independent samples.

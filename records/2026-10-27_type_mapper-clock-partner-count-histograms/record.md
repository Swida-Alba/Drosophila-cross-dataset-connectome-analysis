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
columns MCNS / FAFB / BANC. Bars use the heatmap dataset hues — MCNS
`#1F77B4`, FAFB `#FF7F0E`, BANC `#2CA02C` — with white edges, shared y per
row, bins 0–25 (the profile cap), and a gray band marking ≤3 partner types.
PNG is 240 dpi; SVG keeps editable text (`svg.fonttype="none"`).

## Result

Medians (input / output), with the ≤3 counts:

| scope | MCNS | FAFB | BANC |
|---|---|---|---|
| pan-clock | 17 / 16 (≤3: 0 / 0) | 15.5 / 12 (2 / 1) | 11 / 10 (13 / 26) |
| s-CPDN3 | 17 / 17 (0 / 0) | 15 / 11 (2 / 1) | 10 / 7 (12 / 20) |

Observed maxima: pan MCNS 23/24, FAFB 22/25, BANC 23/24; s-CPDN3 MCNS
23/23, FAFB 22/25, BANC 22/22. MCNS and FAFB are unimodal and near the
profile cap; BANC is broader and flatter with a visible low tail. In FAFB and
BANC the output distribution is shifted left relative to the input.

Files:

- `data/clock_validated_31types/figures/pan_clock_partner_count_histograms.{png,svg}`
- `data/clock_validated_31types/figures/sCPDN3_partner_count_histograms.{png,svg}`
- `data/clock_validated_31types/figures/pan_clock_partner_count_bins.csv`
- `data/clock_validated_31types/figures/sCPDN3_partner_count_bins.csv`
- `data/clock_validated_31types/figures/partner_count_histograms_README.md`

## Gates — all green

- Per-panel bin counts sum to n (245/242/197; 159/157/114).
- Every profile's dict length equals its declared unique-type count.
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

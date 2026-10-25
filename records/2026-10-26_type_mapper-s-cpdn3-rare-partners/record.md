# 2026-10-26 — s-CPDN3 bodyIds with rare partner profiles

## Question

Which s-CPDN3A-E bodyIds have a connectivity profile with at most three upstream or at most
three downstream partners?

## Definition

The **primary** count is the profile's partner-**type** set: `len(upstream_partners)` and
`len(downstream_partners)` in the 21-type profiling run's individual bodyId profiles. These are
the partner sets behind the bodyId Jaccard matrices: top-25 partner bodyIds (expanded to at least
five types), minimum three synapses, mapped to partner types. A bodyId is flagged when either
direction has **≤3 partner types**.

Two diagnostics are reported beside it:

- **profile bodyIds** — retained typed + untyped partner bodyIds inside the profile;
- **raw bodyIds** — distinct partner bodyIds at ≥3 synapses in the full DROCAT connection cache,
  without top-k or typing.

The raw diagnostic is not the Jaccard profile. It distinguishes a genuinely partner-poor neuron
from a profile that is type-sparse because untyped partners were dropped or because top-k kept
only a few types.

## Inputs

- `data/profiling_and_comparison/profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261018_170625/`
  — `profiles/<dataset>/individual/*_s-CPDN3[A-E]_profile.json` and `parameters.json`
  (`top_k=25`, `top_m=5`, `min_synapse_threshold=3`).
- `data/profiling_and_comparison/figures/bodyid_jaccard_apdn3_cpdn3ae/<dataset>_bodyid_order.csv`
  — the s-CPDN3 membership and axis labels.
- DROCAT `cache/<dataset>/connections.parquet` — raw bodyId diagnostic only.

## Results

Primary (≤3 partner types in either direction):

| dataset | n | flagged types | flagged profile bodyIds | flagged raw bodyIds | existing `rare` (<5 types) |
|---|---:|---:|---:|---:|---:|
| MCNS | 159 | **0** | 0 | 0 | 0 |
| FAFB | 157 | **3** | 2 | 2 | 8 |
| BANC | 114 | **26** | 26 | 18 | 38 (+4 unidirectional) |

By subtype (primary): FAFB A 1 / D 2; BANC A 2 / B 9 / C 2 / D 6 / E 7. MCNS has none: its
minimum is 10 upstream types and 6 downstream types.

The 29 primary bodyIds:

| dataset | subtype | bodyId | native type | up types | down types | up raw | down raw | status |
|---|---|---|---|---:|---:|---:|---:|---|
| FAFB | s-CPDN3A | `720575940620032276` | s-CPDN3A_L | 12 | 2 | 14 | 2 | rare |
| FAFB | s-CPDN3D | `720575940607416587` | s-CPDN3D_R | 3 | 10 | 3 | 12 | rare |
| FAFB | s-CPDN3D | `720575940627186435` | s-CPDN3D_L | 3 | 11 | 4 | 12 | rare |
| BANC | s-CPDN3A | `720575941722109754` | CB1791 | 9 | 1 | 19 | 9 | rare |
| BANC | s-CPDN3A | `720575941463294477` | CB1791 | 9 | 2 | 9 | 7 | rare |
| BANC | s-CPDN3B | `720575941409568815` | CB1011 | 1 | 3 | 1 | 11 | rare |
| BANC | s-CPDN3B | `720575941486561933` | CB1011 | 1 | 6 | 2 | 13 | rare |
| BANC | s-CPDN3B | `720575941554637540` | CB3252 | 2 | 7 | 2 | 13 | rare |
| BANC | s-CPDN3B | `720575941558361508` | CB1338 | 2 | 8 | 2 | 17 | rare |
| BANC | s-CPDN3B | `720575941659982360` | CB1011 | 3 | 2 | 3 | 9 | rare |
| BANC | s-CPDN3B | `720575941565828199` | CB1338 | 5 | 1 | 6 | 3 | rare |
| BANC | s-CPDN3B | `720575941530041476` | CB1011 | 9 | 2 | 10 | 8 | rare |
| BANC | s-CPDN3B | `720575941411191723` | CB1011 | 11 | 3 | 15 | 12 | rare |
| BANC | s-CPDN3B | `720575941555853284` | CB1011 | 11 | 3 | 12 | 11 | rare |
| BANC | s-CPDN3C | `720575941564380519` | CB1709 | 4 | 0 | 5 | 8 | unidirectional |
| BANC | s-CPDN3C | `720575941646299080` | CB3095 | 4 | 1 | 5 | 2 | rare |
| BANC | s-CPDN3D | `720575941574962441` | CB3508 | 1 | 6 | 1 | 10 | rare |
| BANC | s-CPDN3D | `720575941501939851` | CB3192 | 2 | 5 | 3 | 13 | rare |
| BANC | s-CPDN3D | `720575941472737803` | CB3764 | 2 | 11 | 3 | 22 | rare |
| BANC | s-CPDN3D | `720575941433443681` | CB3612 | 3 | 0 | 4 | 0 | unidirectional |
| BANC | s-CPDN3D | `720575941645122130` | CB3508 | 3 | 0 | 5 | 0 | unidirectional |
| BANC | s-CPDN3D | `720575941584028511` | CB3508 | 8 | 1 | 10 | 3 | rare |
| BANC | s-CPDN3E | `720575941498271360` | CB2901 | 2 | 0 | 2 | 0 | unidirectional |
| BANC | s-CPDN3E | `720575941631504108` | CB2901 | 3 | 2 | 3 | 3 | rare |
| BANC | s-CPDN3E | `720575941590925964` | CB2901 | 6 | 2 | 8 | 6 | rare |
| BANC | s-CPDN3E | `720575941541371517` | CB2989 | 7 | 1 | 10 | 1 | rare |
| BANC | s-CPDN3E | `720575941536989706` | CB2901 | 7 | 2 | 10 | 3 | rare |
| BANC | s-CPDN3E | `720575941627585337` | CB2989 | 8 | 2 | 9 | 3 | rare |
| BANC | s-CPDN3E | `720575941599724224` | CB2989 | 11 | 3 | 13 | 7 | rare |

The raw bodyId definition (≤3 distinct partners at ≥3 synapses) returns **20** bodyIds: FAFB 2
(`720575940620032276`, `720575940607416587`) and BANC 18. Nine of the 29 type-flagged bodyIds are
not raw-sparse (FAFB 1, BANC 8). The clearest cases are BANC s-CPDN3A `720575941722109754`
(19 up / 9 down raw, but only 1 down type) and `720575941463294477` (9 up / 7 down raw, 2 down
types): they have many individual partners but few typed downstream partners in the profile.

The existing `connectivity_status='rare'` uses <5 partner types and is broader: FAFB 8 and
BANC 38 rare plus 4 unidirectional. The ≤3 list is a strict subset of that status.

## Figure

`cpdn3_partner_count_histograms.png/.svg` — a 3×2 grid: columns are MCNS, FAFB, BANC;
top row input/upstream, bottom row output/downstream. Bars count s-CPDN3 neurons by
profile partner-type count; axes are shared across all six panels; the gray band and dotted
edge mark the ≤3 threshold. Each title carries n, median and the ≤3 count. Medians:
MCNS 17 in / 17 out, FAFB 15 in / 11 out, BANC 10 in / 7 out. Exact bin counts are in
`cpdn3_partner_count_histogram_bins.csv`.

## Outputs

`data/profiling_and_comparison/figures/s_cpdn3_rare_partners/`:

- `cpdn3_rare_partner_profiles.csv` — all 430 s-CPDN3 bodyIds, three flags and all counts.
- `cpdn3_rare_partner_flagged_types.csv` — the 29 primary bodyIds.
- `cpdn3_rare_partner_flagged_raw.csv` — the 20 raw-bodyId bodyIds.
- `cpdn3_rare_partner_summary.csv` — dataset/subtype denominators and counts.
- `cpdn3_partner_count_histograms.png/.svg` — dataset × direction partner-count histograms.
- `cpdn3_partner_count_histogram_bins.csv` — one row per dataset/direction/bin.
- `README.md` — definition, headline, histogram, full primary table, caveats.

The first pass (`run_manifest-20261026_010238.json`) produced the tables only; the
histogram pass reran the same inputs and preserved that manifest beside the new
`run_manifest.json`. The bodyId counts are unchanged.

## Gates — all green

- Every s-CPDN3 bodyId on the Jaccard axes has exactly one profile, and vice versa
  (159 / 157 / 114).
- Profile type counts equal `unique_types_*`, `actual_*_count`, and the dict lengths.
- Typed and untyped partner bodyId sets are disjoint.
- Raw-bodyId flags are a subset of partner-type flags.
- Every flagged row has at least one direction ≤3.
- Histogram bin counts sum to each panel's neuron count (159/157/114).
- Histogram PNG above 50 KB and SVG above 10 KB.

## Caveats

- Partner types are the profile's top-k typed sets, not all anatomical partners. Untyped partners
  are excluded; a profile can be type-sparse while its raw partner count is large.
- The raw diagnostic counts distinct bodyIds with at least one row at ≥3 synapses; it does not
  sum ROIs and does not apply top-k.
- Most s-CPDN3 profiles have status `incomplete` because fewer than 25 partner types remain after
  typing; that is a profile-shape label, not a failed run.
- Full-set analysis, no hemisphere-balanced draws. Use the raw list when the question is literal
  partner-neuron poverty; use the primary list when the question is Jaccard-profile sparsity.

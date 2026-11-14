# 251 — combined connectivity similarity of the 21 clock types (per dataset)

- Date: 2026-11-13
- Script: `analysis/251_combined_21types.py` (single pass, all gates green)
- Datasets: `flywire_FAFB_v783`, `male-cns:v1.0`, `banc_v888` — the live 21-type
  profiling run `profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261018_170625`
- Interpreter: `~/anaconda3/envs/drocat-4.5.0/bin/python`

## Question

The three `jaccard_21types/` pages show a single metric (Jaccard). Write their
combined-metric counterparts: per dataset, a 21x21 type-average page with

    S = (Jaccard + (rank_union + 1) / 2 + cosine) / 3

the "combined connectivity" metric of the 32-type combined inter-type pages
(workspace 248) and the s-CPDN3 bodyId example
(`data/clock_validated_32types/figures/MCNS_sCPDN3_bodyid_heatmap.html`).

## Inputs

`<run>/intra_dataset/<safe>/results/type_avg_bodyid_similarity_{jaccard,
rank_corr_union,cosine}_overall.csv` — the same type-average matrices the three
Jaccard pages use. S is linear in the three metrics, so combining the type
averages equals averaging the bodyId-level S over the same pair sets (the UI
Similarity > Connectivity convention: off-diagonal = all cross-type bodyId
pairs, diagonal = distinct within-type bodyId pairs).

## Key parameters

- Formula `S = (J + (R+1)/2 + C)/3`; rank_union is the raw signed Spearman on
  [-1, 1], mapped to [0, 1] by `(R+1)/2`.
- Order: `docs/type_order.md` with APDN3/l-CPDN3 swapped so APDN3+s-CPDN3A-E is
  contiguous; a solid frame around that block; **no expansion iframe**.
- Ramp: `#FAFAFA` (RGB 250,250,250) at 0 → the dataset blended top (80% theme +
  20% Jaccard red) at 1; zmin 0 / zmax 1; square cells; clustering UI hidden.
- Blended tops: MCNS `#536CA3`, FAFB `#F07310`, BANC `#579128`.

## Main results

| dataset | diagonal min..max | off-diagonal min..max (mean) | page bytes |
|---|---|---|---|
| MCNS | 0.213..0.860 | 0.024..0.825 (0.084) | 5,173,024 |
| FAFB | 0.230..0.817 | 0.025..0.597 (0.095) | 5,173,005 |
| BANCv888 | 0.160..0.784 | 0.027..0.702 (0.091) | 5,173,038 |

Outputs: `data/profiling_and_comparison/figures/combined_21types/`
(`combined_21types_<VOL>_heatmap.html`, `<VOL>_type_avg_combined.csv`,
`README.md`).

## Verification

- Independent recompute of S from the published Jaccard CSV plus the run's
  rank_corr_union / cosine type averages: max abs diff 0.0 on all three
  volumes; symmetric; range within [0, 1].
- Gate: the Jaccard component reproduces the published
  `jaccard_21types/<VOL>_type_avg_jaccard.csv` exactly.
- Headless-Chrome render of the MCNS page: correct title, 21x21 in the swapped
  order, solid frame on the APDN3+s-CPDN3A-E block, colorbar "combined
  connectivity" 0-1 on the #FAFAFA→blue ramp, labels on both axes, no iframe,
  clustering UI hidden.

## Decisions

- "Combined" = the three-metric formula per dataset (user-confirmed), not a
  cross-dataset pool.
- Layout mirrors the Jaccard pages (order + frame) but drops the expansion
  iframe (user-confirmed); no 21-type combined bodyId page exists to embed.
- 0-endpoint `#FAFAFA` per the user (2026-11-13), matching vispath's native
  empty-cell paint and the FM transmitter ramps' 250 start.

## Next steps

- None required. If a bodyId-level combined expansion is wanted later, build it
  from the run's bodyId matrices and re-add the iframe.
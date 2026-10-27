# 2026-10-27 — extracted cd2 + d1 bodyId heatmaps

## Question

Extract the cd2 + d1 bodyId similarity heatmaps for MCNS and FAFB, matching the
cd2/d1-only annotation files, to support manual regrouping.

## Method

`168_cd2_d1_extract_heatmaps.py` subsets the existing 31-type combined bodyId
matrices (`similarity/{MCNS,FAFB}_DN3_bodyid_combined_ordered.csv`) to the 28
cells whose `type31` is `s-CPDN3cd2` or `s-CPDN3d1`. Rows and columns follow
the current type order (cd2 then d1) and the refined within-type order from
`*_DN3_bodyid_order.csv`. Both axes carry type-block labels; hover cells show
the bodyId/native label. Pages use the vispath heatmap backend with the white →
blended-theme ramp.

## Result

| dataset | cells | cd2 | d1 | HTML | bytes |
|---|---:|---:|---:|---|---:|
| MCNS | 28 | 18 | 10 | `MCNS_cd2_d1_bodyid_heatmap.html` | 5,246,563 |
| FAFB | 28 | 16 | 12 | `FAFB_cd2_d1_bodyid_heatmap.html` | 5,254,621 |

Previews `MCNS_cd2_d1_bodyid_preview.png` and
`FAFB_cd2_d1_bodyid_preview.png` are cropped screenshots. Extracted matrices
and orders are in the annotation folder:

- `MCNS_cd2_d1_bodyid_combined.csv`, `MCNS_cd2_d1_bodyid_order.csv`
- `FAFB_cd2_d1_bodyid_combined.csv`, `FAFB_cd2_d1_bodyid_order.csv`

## Gates — all green

- 28 cells per dataset; type counts 18+10 (MCNS), 16+12 (FAFB).
- Extracted matrix equals the full matrix at those bodyIds, is symmetric and
  has no missing cells.
- Both axes carry the cd2/d1 labels; every axis label is present in the HTML.
- Both HTML files are >5 MB and have a preview.

## Caveats

- The pages keep the current type order and do not re-cluster the 28 cells; the
  cross-block values are visible but the blocks are not merged.
- Hover is required to read individual bodyIds; the annotation CSVs carry the
  same order for reference.
- Only MCNS and FAFB are extracted; BANC is not included.
- The heatmap values are the combined S = (Jaccard + (rank_union + 1)/2 +
  cosine)/3 from the 31-type production.

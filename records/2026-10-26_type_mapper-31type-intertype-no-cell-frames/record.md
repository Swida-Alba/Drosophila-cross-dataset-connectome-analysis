# 2026-10-26 — 31-type inter-type pages without per-cell frames

## Question

Remove the per-cell dashed outline from the three 31-type inter-type
similarity heatmaps.

## Method

Rerender the three 31 × 31 pages with `blocks=None`, so the vispath
`_type_axis_script` does not add a dotted rectangle per diagonal type cell.
Both axes keep all 31 type labels. The type means and type order are
unchanged.

## Result

| dataset | page | bytes | sha256 |
|---|---|---:|---|
| MCNS | `figures/MCNS_31type_intertype_heatmap.html` | 5,246,905 | `ca97329fc679…` |
| FAFB | `figures/FAFB_31type_intertype_heatmap.html` | 5,246,902 | `8b216561ff82…` |
| BANC | `figures/BANC_31type_intertype_heatmap.html` | 5,239,196 | `52b36c2572db…` |

## Gates — all green

- No `dash:'dot'` per-cell shape remains in any page.
- All 31 type labels are present on each page.
- Each page is above 1 MB.
- The 31 × 31 matrices and type order are unchanged.

## Caveats

- The page now has no type/category frames at all; only the labels remain.
- The pages still carry the vispath controls, including clustering/ordering
  controls; the canonical type order is unchanged until a control is used.

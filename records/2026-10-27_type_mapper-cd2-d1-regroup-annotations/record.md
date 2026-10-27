# 2026-10-27 — cd2 + d1 regrouping annotations (MCNS, FAFB)

## Question

Create annotation files for the s-CPDN3cd2 and s-CPDN3d1 cells only, one per
dataset, to support manual regrouping.

## Method

Filtered the 31-type annotations to `s-CPDN3cd2` and `s-CPDN3d1`, preserving
the original columns. Added:

- `side` — MCNS `somaSide`, FAFB `hemisphere`;
- `manual_group` — seeded with the current `type31`, to be edited;
- `notes` — blank;
- `heatmap_order` — 1–28, matching the extracted cd2+d1 heatmap axes.

Rows follow the heatmap axis order: cd2 then d1, refined within-type order.
BodyIds remain strings.

Files:
`workspaces/mcns_combined_isolate_20261026/manual_groups/data/cd2_d1_regrouping/`

## Result

| dataset | cd2 | d1 | total |
|---|---:|---:|---:|
| MCNS | 18 (9 L / 9 R) | 10 (5 / 5) | 28 |
| FAFB | 16 (8 L / 8 R) | 12 (6 / 6) | 28 |

MCNS cd2 is SMP218/SMP222/SMP223 plus two CB3508 cells; MCNS d1 is all SMP219.
FAFB cd2 mixes native s-CPDN3C and s-CPDN3D; FAFB d1 is mostly s-CPDN3D with
one s-CPDN3C.

## Gates — all green

- 28 rows per dataset; cd2 + d1 counts match the source annotations.
- Every row has an L/R side.
- CSV row order equals the extracted heatmap axis order (28/28).
- No source annotation was modified.

## Caveats

- `manual_group` is a working column; it starts equal to `type31` and does not
  change the canonical 31-type tables.
- Side sources differ by dataset (MCNS somaSide, FAFB hemisphere).

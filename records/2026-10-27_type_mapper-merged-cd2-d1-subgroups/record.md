# 2026-10-27 — merge cd2/d1 subgroups and remap

## Question

Merge the seven MCNS/FafB cd2/d1 subgroups as requested:
m1+m2, f2+f4, m5+m6+m7, f6+f7, then refresh the connectivity mapping and
skeleton scenes.

## Method

`172_merge_cd2_d1_subgroups.py` sets `notes` to the merged labels and keeps
the original seven-group label in `subgroup_7`:

- MCNS: m1+m2 → m12 (8), m5+m6+m7 → m567 (10), m3 (6), m4 (4);
- FAFB: f2+f4 → f24 (8), f6+f7 → f67 (10), f1 (6), f3 (2), f5 (2).

`173_merged_cd2_d1_subgroup_mapping.py` averages the existing MCNS×FAFB
combined bodyId matrix within merged groups and finds the best injective map
(4 MCNS groups onto 4 of 5 FAFB groups), with 1,000 bootstrap draws.
`174_merged_cd2_d1_subgroup_scenes.py` renders both merged scenes through
DROCAT visualization>skeleton with a tree legend.

## Result

Connectivity mapping:

| MCNS | n | FAFB | S | bootstrap |
|---|---:|---|---:|---:|
| m12 | 8 | f24 | 0.352 | 1.00 |
| m3 | 6 | f1 | 0.294 | 1.00 |
| m4 | 4 | f3 | 0.228 | 1.00 |
| m567 | 10 | f67 | 0.265 | 1.00 |

FAFB f5 is unmatched (maximum S 0.117). All assigned pairs are row-best;
m4→f3 is the least certain row-best in the bootstrap (0.679, with f24 0.285
and f1 0.036).

Scenes:

| dataset | groups | bytes | sha256 |
|---|---|---:|---|
| MCNS | m12, m3, m4, m567 | 8,469,533 | `da0aa4ad3427…` |
| FAFB | f1, f24, f3, f5, f67 | 7,758,650 | `f01c084ca2ff…` |

Previews `mcns_cd2_d1_merged_subgroups_preview.png` and
`fafb_cd2_d1_merged_subgroups_preview.png`.

## Gates — all green

- Merged counts 8/6/4/10 (MCNS) and 6/8/2/2/10 (FAFB); 28 cells each.
- 4×5 connectivity matrix finite; injective map leaves exactly f5 unmatched.
- 1,000 bootstrap draws; all four assigned groups 1.00.
- Both scenes have the expected group labels and are above 1 MB.
- `subgroup_7` preserves the previous labels.

## Caveats

- The merge is annotation-only; no connectivity values were recomputed from
  raw profiles. The mapping uses the existing cross-dataset combined S matrix.
- f5 has no strong MCNS partner (max 0.117), so it remains unmatched rather
  than being forced into the injective map.
- m4→f3 is the weakest assigned pair; f24 is a secondary match (0.285
  row-best bootstrap).
- The earlier seven-group mapping and scenes remain on disk as history; the
  merged versions are the current outputs.

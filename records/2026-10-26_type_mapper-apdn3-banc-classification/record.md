# 2026-10-26 — APDN3 a–d BANC classification from the subtype deck

## Question

Read `figures/type_mapper-apdn3-subtype-crops.pptx` and update the APDN3
a–d classification across the three datasets.

## Deck

Page 7 defines the four MCNS subtypes and assigns all 12 FAFB and 12 BANC
bodies. Subtype → group:

| subtype | APDN3 group |
|---|---|
| CL125 | APDN3a |
| PLP080 | APDN3b |
| SLP249 | APDN3c |
| SLP250 | APDN3d |

Deck BANC assignments:

| group | subtype | BANC bodyIds |
|---|---|---|
| APDN3a | CL125 | 720575941457820998, 720575941481759139, 720575941498950562, 720575941681970109 |
| APDN3b | PLP080 | 720575941459348895, 720575941472459531 |
| APDN3c | SLP249 | 720575941414650516, 720575941439647199, 720575941462805203, 720575941499911803 |
| APDN3d | SLP250 | 720575941482278083, 720575941514761804 |

## Method

Audit the 36 deck bodyIds against the current MCNS, FAFB and BANC tables.
MCNS and FAFB already matched the deck exactly (4/2/4/2), so no change was
needed and their scenes were left untouched. BANC had APDN3a 4 (CL125) and
APDN3d 8 (the remaining three subtypes); the eight d cells were split by the
deck assignment, the BANC table reordered by average-linkage blocks from the
BANC similarity matrix, and the BANC tree-legend scene regenerated with the
same `VisualizeSkeleton` backend.

The pre-update BANC scene is preserved as
`manual_groups_renamed_BANC_pre_apdn3.html`.

## Result

| group | subtype | MCNS | FAFB | BANC |
|---|---|---|---:|---:|---:|
| APDN3a | CL125 | 4 | 4 | 4 |
| APDN3b | PLP080 | 2 | 2 | 2 |
| APDN3c | SLP249 | 4 | 4 | 4 |
| APDN3d | SLP250 | 2 | 2 | 2 |

BANC is now 16 groups / 126 neurons in the scene. Six BANC rows changed
group (2 b, 4 c); the 2 SLP250 cells stayed APDN3d. `APDN3_subtype_map.csv`
records all 36 bodyIds and flags the six regrouped rows `changed=true`. The BANC table keeps the old a/d name
in `previous_group` and the deck evidence in `evidence`.

Scene: `manual_groups/scenes/manual_groups_renamed_BANC.html` — 25,394,267
bytes, sha256 `32db4b39cdac…`; tree legend, APDN3a/b/c/d = 4/2/4/2.
Headless-Chrome screenshot confirmed the 16-group legend.

## Gates — all green

- All 36 deck bodyIds are present exactly once in their dataset tables.
- MCNS and FAFB already match the deck (no changes).
- BANC APDN3a/b/c/d sizes are 4/2/4/2; all 126 BANC cells remain assigned.
- BANC scene has 16 groups and shows every APDN3a–d label.
- Scene is above 1 MB and the visualization manifest says `legend_mode=tree`.
- The pre-update BANC scene is preserved byte-for-byte.

## Caveats

- BANC subtype membership is the deck's connectivity transfer of MCNS cell
  types, not a native BANC annotation.
- Morphology agrees with the deck's assignment on 20/24 cells (FAFB 11/12,
  BANC 9/12); connectivity, not morphology, chose the classes.
- MCNS/FAFB scenes are unchanged because their APDN3 a–d assignments already
  matched; only the combined APDN3 map was written for them.
- The bodyId heatmaps still carry the pre-rename labels; this update concerns
  the APDN3 group table and BANC scene.
- The BANC scene HTML is untracked; the record stores sha256 and bytes.

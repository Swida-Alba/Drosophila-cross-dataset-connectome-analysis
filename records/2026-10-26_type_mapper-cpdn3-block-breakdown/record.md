> Extended by `2026-10-26_type_mapper-cpdn3-skeleton-population-pages/` with skeleton and population pages.

# 2026-10-26 — s-CPDN3 block-wide breakdown sheet

## Question

Using page 5 of `figures/type_mapper-apdn3-subtype-crops.pptx` as the
reference, write a compact breakdown file of the s-CPDN3 subtypes: block-wide
view, only the type annotated, no bodyIds and no similarity values.

## Method

- Twelve s-CPDN3 subtypes (s-CPDN3a1 … s-CPDN3e2), three volumes.
- Block-wide frame: the 9-layer lateral/ventral plate block from
  `records/2026-10-09_type_mapper-cropping-midline-test/midline_measurement.json`,
  applied per volume and shared by all twelve types.
- Images: the per-type front profiles from the 31-type scenes, cropped to the
  block frame. The profiles are already isolated to their layer.
- Layout: one A4 portrait page, 12 rows × 3 volume columns, row labels are
  the subtype names only; no counts, bodyIds, Jaccard or morphology text.

## Result

`figures/type_mapper-cpdn3-subtype-crops.pptx` — one page, 5,520,646 bytes,
sha256 `1ab42bdb2fe73215…`, 36 block crops.

Block boxes (source-pixel coordinates on the 3200×1800 profiles):

| volume | box (x0,y0,x1,y1) | crop size |
|---|---|---|
| MCNS | 1052,488,2158,1178 | 1107×691 |
| FAFB | 1076,523,2152,1125 | 1077×603 |
| BANC | 954,589,2106,1074 | 1153×486 |

Preview: `figures/type_mapper-cpdn3-subtype-crops/1.png` (962,411 bytes).
Crop manifest: `figures/cpdn3_subtype_crops/block_crops_manifest.csv`
(36 rows with box, size, aspect and hash). The crop PNGs themselves live in
`data/processed/cpdn3-block-breakdown-*` and are untracked.

## Gates — all green

- 36 crops (12 types × 3 volumes), each at least 50×50.
- One A4 portrait page with 36 pictures, 12 type row labels and 3 volume
  headers.
- No `bodyId`, count, `Jaccard`, `Morph` or `n=` text on the page.
- Midline drift of the block frame is within the 52-series noise floor
  (1–2 px).
- The preview is above 50 KB.

## Caveats

- The block-wide frame is the APDN3 deck’s lateral/ventral plate frame; it is
  shared by all s-CPDN3 subtypes and is not re-fitted per subtype.
- Images inherit the 31-type palette colours.
- BANC has few cells in some subtypes, so several BANC cells are sparse by
  data, not by cropping.
- The crop PNGs are untracked; hashes are in the manifest and this record.

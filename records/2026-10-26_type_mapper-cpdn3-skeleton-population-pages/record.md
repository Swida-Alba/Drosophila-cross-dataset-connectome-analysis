# 2026-10-26 — s-CPDN3 skeleton and population pages

## Question

Add two more compact pages to the s-CPDN3 breakdown sheet: a skeleton view
with left-right symmetric frames, and a population view. Type labels only, no
bodyIds, counts or similarity values.

## Method

- The existing block-wide page was kept unchanged (its 36 image hashes are
  gated).
- Skeleton page: each subtype's own skeleton ink box, mirrored about the
  volume midline to equal left/right extents, padded by 2% of the source
  image per margin.
- Population page: the volume's population frame (validated clock population
  except l-LNv), shared by all twelve subtypes.
- Both pages use the same 12 subtype rows × 3 volume columns, type-only row
  labels and the three volume headers.

## Result

`figures/type_mapper-cpdn3-subtype-crops.pptx` — 3 A4 portrait pages,
14,350,688 bytes, sha256 `7c0fdeaac0534aee…`:

1. block-wide (from 149)
2. skeleton (left-right symmetric)
3. population

Previews: `figures/type_mapper-cpdn3-subtype-crops/{1,2,3}.png`
(2.png 910 KB, 3.png 935 KB). Crop manifests, 36 rows each:
`figures/cpdn3_subtype_crops/{block,skeleton,population}_crops_manifest.csv`.

Skeleton boxes are per subtype (e.g. MCNS s-CPDN3a1
[1143,505,2069,1020]); population boxes are per volume:
MCNS [1052,488,2088,1178], FAFB [1077,523,2152,1125],
BANC [954,589,2088,1074].

## Gates — all green

- Three pages, 36 pictures on each, block-page image set unchanged.
- Skeleton box is symmetric about the projected volume midline and contains
  the subtype's skeleton core; drift 1–2 px.
- Population box is one frame per volume.
- Each page has all twelve type labels and three volume headers.
- No `bodyId`, count, `Jaccard`, `Morph` or `n=` text.
- Previews above 50 KB.

## Caveats

- The population frame and block-wide frame nearly coincide: the block's
  silhouette is the population box, so pages 1 and 3 look very similar.
- Skeleton crops are per subtype, so their scale varies across rows; they
  are not a common anatomical frame.
- Crop PNGs remain untracked under `data/processed/`; manifests carry hashes.

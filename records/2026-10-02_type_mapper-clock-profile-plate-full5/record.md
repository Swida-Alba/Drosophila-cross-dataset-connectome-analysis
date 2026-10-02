# full5: plate page 1 on the curated palette

**Date** 2026-10-02 · **Scripts** `analysis/04_export_clock_profiles.py --skeleton-mode tube
--stamp full5`, then `analysis/05_profile_plate_pptx.py --stamp full5 --single-page`
**Datasets** `flywire_FAFB_v783`, `male-cns:v1.0`, `banc_v888`

## Question

Page 1 with the 21 clock types coloured from `user_data/clock_neuron_palette.csv` instead of the
old positional hue list, no type drawn in black, and the s-CPDN3 rows in plain alphabetical order.

## Parameters (from `04`'s manifest, not from the defaults as written)

- `neuron_alpha` **0.6**, `mesh_alpha` **0.02**,
  skeleton mode `tube`, viewport 1600×900 at scale 2.
- Renders: FAFB 159.5 s, MCNS 79.4 s, BANC 234.2 s
  (473.1 s for the 63 profiles).
- Palette consumed: `clock_neuron_palette.csv` at sha
  `None…`, recorded by `04` in
  `data/raw/skeleton_profiles/type_mapper-full5/render_params.json` and checked by `05`.

## Result

1 slide × 21 rows. FAFB cell 25.73 mm wide,
row 12.81 mm at 0.25 mm pitch, block 116.6 mm of the
210 mm page; `shapes_overflowing_page = []`.

Verified after the run, independently of the file the render consumed:

- 63 embedded pictures, all distinct, **63/63 hash-match**
  `data/processed/type_mapper-full5/px_<COL>_<TYPE>.png`.
- 21/21 rows hold their own type's three cells, widest within-row vertical spread **0.00 mm**.
- 7 of the 8 hue-separable recoloured types land on the target hue within 6.7°; the pre-swap
  alternative is 10–46° away. The l-LNv/s-LNv pair, which differ only in lightness, was judged
  relatively (ink luminance 0.800 vs 0.778). DN1a's pale lilac cannot be measured by hue at all:
  the brain mesh accumulates across overlapping triangles and contributes higher-spread orange
  pixels than the tint itself, so it rests on the palette SHA-1 chain.

## Decisions

- Colour is curated data keyed to the type name, so a subset render and a full render agree and a
  row reorder repaints nothing.
- The palette is the previous 20 hues reassigned plus one new value (`#70883a`) standing in for
  the retired black — not a designed palette.
- `05`'s provenance note now reads its alphas from `render_params.json`; it had stated
  "neuron alpha 0.5" through three palette changes.

## Next

Supersede `full4` renders, cells and record into `archive/2026-10-02_pre-full5/`. Re-run 04→05 on
a clean head for a quotable page 1.

DROCAT `76777ad` at write time, `drocat_dirty: True` — per `AGENTS.md` §5 a dirty tree is a
working figure, not a quotable one. The chain also spanned a head move: stage 04 *started* on
`9004dda` (measured in the run log at 16:12:26) and every record was written after it reached
`76777ad`, so provenance names one tree while page 1's pixels may span two. `statvis`, which
`visualize_skeleton` imports at module level, was among the files dirty mid-chain.

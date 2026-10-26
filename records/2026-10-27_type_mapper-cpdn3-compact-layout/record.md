> Superseded by `2026-10-27_type_mapper-cpdn3-variable-row-layout/`: row heights now follow each row’s content.

# 2026-10-27 — compacted s-CPDN3 breakdown sheet

## Question

Minimize the row spacing and make the three-page s-CPDN3 breakdown sheet more
compact.

## Method

The layout constants in `149` (block page) and `150` (skeleton/population
pages) were changed from 19.0 mm rows with a 2.0 mm gap to **21.6 mm rows with
a 0.3 mm gap**, keeping the 12 rows and 3 volume columns. Images scale to the
new row height; the page now reads as one tight grid.

## Result

`figures/type_mapper-cpdn3-subtype-crops.pptx` — 3 A4 portrait pages,
14,350,745 bytes, sha256 `d6938cc39e1a…`.

- 1 block-wide, 2 skeleton (left-right symmetric), 3 population.
- 36 pictures per page; type-only labels.
- Previews: `1.png` 1.1 MB, `2.png` 923 KB, `3.png` 1.1 MB.

## Gates — all green

- Three pages, 36 pictures each, all 12 type labels and 3 volume headers.
- No bodyId, count, Jaccard, Morph or n= text.
- Row gap 0.3 mm; rows fill the page without overlap.

## Caveats

- The crop images are unchanged; only the page layout changed.
- The population frame nearly coincides with the block-wide frame, so page 3
  still resembles page 1.

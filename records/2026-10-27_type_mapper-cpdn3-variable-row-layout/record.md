# 2026-10-27 — per-row heights in the s-CPDN3 breakdown sheet

## Question

The compact sheet should adjust each row's space because the three volumes'
images have different heights in each row.

## Method

Replaced the fixed 21.6 mm row height with a `variable_layout`:
- each row's height is the tallest image in that row at the volume's column
  width;
- a single global scale keeps the column widths and row heights inside the
  page (height first, then width);
- rows are stacked with a 0.3 mm gap; images fill their column width and are
  centered vertically in the row.

Applied to all three pages through `149` and `150`.

## Result

`figures/type_mapper-cpdn3-subtype-crops.pptx` — 3 A4 portrait pages,
14,350,798 bytes, sha256 `38965a8f74bb…`.

- Block page: rows near the prior height (similar aspects across volumes).
- Skeleton page: rows now vary with each subtype's skeleton aspect; because
  the skeleton crops are wide, the page ends higher and leaves bottom space
  rather than stretching rows.
- Population page: same aspect family as block, so rows are near the prior
  compact height.
- 36 pictures per page; type-only labels.

## Gates — all green

- Three pages, 36 pictures each, all 12 type labels and 3 volume headers.
- No bodyId, count, Jaccard, Morph or n= text.
- Row heights follow the tallest image in the row; no overlap.

## Caveats

- The skeleton page is shorter than the page because its wide crops are
  width-limited; increasing row height would distort them.
- The crop images are unchanged; only the page layout changed.
- The fixed 21.6 mm layout from the previous pass is superseded.

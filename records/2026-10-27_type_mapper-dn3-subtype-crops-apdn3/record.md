# 2026-10-27 — DN3 subtype crop deck with APDN3a–d

## Question

Add the four APDN3 subtypes to `figures/type_mapper-cpdn3-subtype-crops.pptx`,
so the three crop pages cover APDN3a–d as well as the 12 s-CPDN3 subtypes.

## Method

`149_cpdn3_block_breakdown.py` and
`150_cpdn3_skeleton_population_pages.py` now use:

```
TYPES = APDN3a, APDN3b, APDN3c, APDN3d,
        s-CPDN3a1, s-CPDN3a2, s-CPDN3ab1, s-CPDN3b1,
        s-CPDN3bd1, s-CPDN3c1, s-CPDN3cd1, s-CPDN3cd2,
        s-CPDN3d1, s-CPDN3d2, s-CPDN3e1, s-CPDN3e2
```

`149` rebuilds the block-wide page from the 31-type scene front profiles;
`150` appends the skeleton (left-right symmetric) and population pages. Each
page is A4 portrait with 16 type rows × 3 volume columns, the variable row
layout from the 12-row version, and type-only labels. APDN3 rows sit above the
s-CPDN3 rows. Page titles now say “DN3 subtypes — … 16 types × 3 volumes”.

## Result

`figures/type_mapper-cpdn3-subtype-crops.pptx` — 3 A4 portrait pages,
19,883,850 bytes, sha256 `df28ee7f72c2…`.

- 48 pictures per page (16 types × 3 volumes), 144 total.
- APDN3a–d + 12 s-CPDN3 labels on every page; no bodyIds, counts or similarity.
- Block crops 48 rows; skeleton and population manifests 48 rows each.
- Previews: `1.png` 974,049 B; `2.png` 1,373,542 B; `3.png` 923,758 B.

## Gates — all green

- 3 pages, 48 pictures each, all 16 type labels and 3 volume headers.
- No Jaccard/Morph/n=/bodyId text.
- Rows follow the variable layout, no overlap; APDN3 rows are populated in all
  three volumes.
- Block page hashes preserved by `150` while appending.

## Caveats

- Sixteen rows make each image about 25% shorter than the 12-row sheet; the
  APDN3 rows are the same scale as the s-CPDN3 rows.
- Labels use APDN3a–d (not the CL125/PLP080/SLP249/SLP250 native names).
- The deck keeps its `type_mapper-cpdn3-subtype-crops` filename.
- The palette, scene renders and deck hashes were superseded by `164` on the
  same day; a counts page was added by `166` (deck is now 4 pages).
- The deck was open in PowerPoint during the render (lock file present);
  close/reopen it to view the new pages without overwriting them.

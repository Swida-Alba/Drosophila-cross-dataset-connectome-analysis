# 2026-10-27 — DN3 subtype counts by dataset with L/R breakdown

## Question

Add the per-type neuron count for each dataset, including the left/right split,
to `figures/type_mapper-cpdn3-subtype-crops.pptx`.

## Method

`149_cpdn3_block_breakdown.py` now provides `counts_by_side()`, which reads the
16-type annotations and joins the side sources:

- MCNS: `neuron_indexes/male-cns_v1_0/neuron_index.parquet` → `somaSide`
  (L/R; agrees with the `_L/_R` instance suffixes);
- FAFB: `neuron_indexes/flywire_FAFB_v783/neuron_index.parquet` → `hemisphere`
  (left/right);
- BANC: `data/clock_validated_expanded/BANC_validated_198_somaSide.csv` →
  curated `soma_side` (left/right).

The counts cover the same 16 types as the crop pages (APDN3a–d + 12 s-CPDN3;
l-CPDN3 excluded). `150_cpdn3_skeleton_population_pages.py` writes
`figures/cpdn3_subtype_crops/dn3_subtype_counts.csv` and adds page 4, an
18-row × 4-column A4 table (`Subtype`, then `MCNS`, `FAFB`, `BANC` as
`n (L / R)`), with a totals row and a note about BANC d1's CB3767 cell.

## Result

Totals: MCNS 171 (86 L / 85 R), FAFB 169 (84 / 85), BANC 127 (65 / 62).
Every type has a side for every annotated cell; no U cells.

Notable lateralization: BANC s-CPDN3a2 3 (3/0), bd1 3 (0/3), d2 1 (0/1),
e1 7 (6/1), cd2 21 (16/5); FAFB a1 22 (10/12), ab1 10 (6/4), e2 13 (5/8).

Deck: 4 A4 pages, 19,895,830 B, sha256 `3bc7bcb99acb…`. Pages 1–3 keep the
48 pictures each; page 4 is the counts table. Previews:
`1.png` 1,001,547 B, `2.png` 1,414,566 B, `3.png` 951,003 B,
`4.png` 94,260 B.

Counts table: `figures/cpdn3_subtype_crops/dn3_subtype_counts.csv` — 51 data
rows (`type31`, `dataset`, `n`, `L`, `R`, `U`), including the three totals.

## Gates — all green

- 16 types × 3 datasets: every cell has an L/R side; per-type n sums to the
  annotation row count (171/169/127).
- Counts page has all 16 type labels and the `All 16 types` totals row.
- Image pages still have 48 pictures each and no data text; page 4 has no
  images.
- Deck 4 pages; previews 2–4 above 50 KB.

## Caveats

- Counts are annotated cells, not profiled cells: BANC s-CPDN3d1 includes
  CB3767 (no connectivity profile), so its crop row shows 8 of 9 d1 profiles.
- Side sources are dataset-specific (MCNS somaSide, FAFB hemisphere, BANC
  curated soma_side); no unknown-side cells occur in these 16 types.
- l-CPDN3 is excluded from this sheet, so totals are APDN3a–d + s-CPDN3 only.
- Some BANC subtypes are strongly lateralized (a2, bd1, d2, e1, cd2), which is
  visible in the L/R columns.

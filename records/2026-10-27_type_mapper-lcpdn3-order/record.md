# 2026-10-27 — l-CPDN3 after DN2 in the 31-type order

## Question

Move l-CPDN3 between DN2 and APDN3 so the 31-type order matches
`data/profiling_and_comparison/figures/jaccard_21types`.

## Method

- `156_reorder_lcpdn3.py` reordered the 31-type dictionary, per-dataset
  annotations, combined table, type-mean matrices/counts/orders and palette.
  No membership or S value changed.
- `155` rerendered the three 31 × 31 inter-type heatmaps in the new order,
  still without per-cell outlines.
- `146` rerendered the three 31-layer tree scenes with the new layer order.
- `147` refreshed the deck/scene manifests and put l-CPDN3 first on the DN3
  plate page, so pages 5–6 read … DN2 → l-CPDN3 → APDN3a–d → s-CPDN3.

Final order:
`l-LNv, s-LNv, 5th-LNv, LNd_CRY+_ITP+, LNd_CRY+, LNd_CRY-, LPN, DN1a,
DN1pA–E, DN2, l-CPDN3, APDN3a–d, s-CPDN3a1 … s-CPDN3e2`.

## Result

| item | result |
|---|---|
| 31-type annotations | 245 / 242 / 198 rows reordered |
| type-mean matrices | 31 × 31 reindexed; values unchanged |
| inter-type heatmaps | MCNS `79451074c869…`, FAFB `645d99700f48…`, BANC `3db6820cfd78…` |
| tree scenes | MCNS `0070fc43bc9a…`, FAFB `f2ea9493d17f…`, BANC `d529c5289ad1…` |
| deck | 14 pages, 87,245,894 bytes, sha256 `80d147316056…`; page 6 starts with l-CPDN3 |

Sizes of the three 31 × 31 pages unchanged; only the type order changed.

## Gates — all green

- l-CPDN3 sits exactly between DN2 and APDN3a.
- All type31 sets remain 31 types; counts unchanged.
- Matrix values are unchanged up to reindexing.
- All 31 heatmap pages/labels and tree scenes carry the new order.
- Deck page 6 starts with l-CPDN3; the 14-page structure is unchanged.

## Caveats

- The DN3 APDN3/s-CPDN3 bodyId figures still exclude l-CPDN3, so they are
  unaffected.
- The archive of the eight exploratory s-CPDN3 folders is a separate commit.
- Tree scene HTMLs remain untracked; the combined manifest stores their hashes.

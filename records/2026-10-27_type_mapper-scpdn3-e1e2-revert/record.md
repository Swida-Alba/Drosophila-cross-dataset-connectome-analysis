# 2026-10-27 — revert the e2→e1 moves in the balance-max regroup

## Question

The two MCNS e2→e1 moves should be reverted. Check the FAFB e2→e1 move as
well and update the regrouped annotations, heatmaps and scenes.

## What was reverted

| dataset | bodyId | side | move | tier | reason |
|---|---|---|---|---|---|
| MCNS | 64828 | R | e2→e1 | supported | user instruction |
| MCNS | 144835 | L | e2→e1 | mean-only-linker | user instruction |
| FAFB | 720575940619354673 | R | e2→e1 | supported | CB2901 link partner of MCNS 64828 |

The FAFB check: 720575940619354673 is the only FAFB e2→e1 cell. It shares
`CB2901` with 14 MCNS `SLP266` cells; before this change two of those MCNS
partners (64828 and 144835) moved to e1, but after the MCNS revert **all 14
stay in e2**. Keeping the FAFB move would therefore split the cross-dataset
CB2901/SLP266 cluster. The FAFB cell's connectivity still favours e1
(margin −0.1088; top-10 assigned 0.3 / other 0.7), so this is a deliberate
consistency call, not a connectivity call; the conflict is recorded in
`reverted_cells.csv`.

`190_revert_e1e2_moves.py` reverts the three cells in the full annotation
tables. The remaining set has **16 moves** (MCNS 8, FAFB 8). `188` and `189`
were parameterized and re-run with the new annotation folder and tags.

## Result

Counts after the revert:

| group | MCNS | FAFB |
|---|---:|---:|
| a1 | 20 | 20 |
| a2 | 9 | 9 |
| ab1 | 12 | 12 |
| b1 | 16 | 17 |
| bd1 | 8 | 8 |
| c1 | 14 | 12 |
| cd1 | 17 | 15 |
| cd2 | 11 | 12 |
| d3 | 10 | 9 |
| d1 | 10 | 10 |
| d2 | 8 | 8 |
| e1 | **10** | **12** |
| e2 | **14** | **13** |

- L/R: MCNS max 1 / sum 3; FAFB max 3 / sum 13. The FAFB e2 group returns to
  its pre-existing 5L/8R skew, which is exactly the dataset's pre-existing
  maximum, so the 184/185 rule still passes.
- MCNS–FAFB count gap: **10** (max 2), up from 8 in generation 1. The revert
  costs two gap units but keeps the E cluster on one side.
- Alternative checked: keep the FAFB e2→e1 move (revert MCNS only) gives gap
  12 (max 3) and FAFB L/R 2/11; it splits the CB2901/SLP266 cluster. The
  chosen version (revert both) has a better count gap (10 vs 12) and cluster
  consistency, at the cost of FAFB L/R max 3 vs 2.

Deliverables:

- Annotations and tables:
  `data/cd2_d1_regrouping/balance_max_e1e2_reverted/` —
  `{MCNS,FAFB}_sCPDN3_balance_max_annotation.csv` (`move_tier = reverted` on
  the three cells), `{MCNS,FAFB}_balance_max_moves.csv` (16 moves),
  `reverted_cells.csv`, `balance_max_group_counts.csv`, `group_gaps.csv`.
- Heatmaps:
  `figures/cd2_d1_regrouping/sCPDN3_balance_max_e1e2_reverted_heatmap_MCNS.png/svg`
  and `…_FAFB.png/svg` (before/after, group and L/R strips, 16 moves marked).
- Scenes:
  `scenes/mcns_scpdn3_balance_max_e1e2_reverted.html` (13,828,920 B) and
  `scenes/fafb_scpdn3_balance_max_e1e2_reverted.html` (12,681,847 B), 13
  layers each; the tree legend shows MCNS e1 10 / e2 14 and FAFB e1 12 /
  e2 13. Previews: `…_preview.png`.

## Gates — all green

- Three reverted cells were e2→e1 moves and now sit in e2.
- 159 MCNS / 157 FAFB cells; 16 moves (MCNS 8, FAFB 8).
- Counts match the expected vectors; L/R max/sum MCNS 1/3, FAFB 3/13 (both
  within the pre-existing maxima 1 and 3).
- Count gap 10, max 2.
- Heatmaps written for both volumes; both scenes > 1 MB, every layer label
  present, previews written.

## Caveats

- This is working generation 2; the canonical 31-type tables, decks and
  production heatmaps still carry the old labels.
- The FAFB e2→e1 move has strong connectivity support and is reverted only
  for cross-dataset consistency after the MCNS correction. If the FAFB
  connectivity is preferred, keep `720575940619354673` in e1: the count gap
  becomes 12 (max 3) and FAFB L/R returns to 2/11.
- The E-cluster decision is based on name-level CB2901 links (many-to-one),
  not a one-to-one bodyId homolog pairing; no fine morphology was checked
  beyond the rendered skeletons.
- `d3` remains working-only; scene HTML files are untracked, their manifests
  and previews are tracked.

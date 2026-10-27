# 2026-10-27 — switch-supported s-CPDN3 moves: left/right check and before/after heatmaps

## Question

Ignoring BANC, do the 12 switch-supported MCNS/FAFB s-CPDN3 cells keep the
left/right balance acceptable when moved to their best other group, and what
does the bodyId connectivity matrix look like before and after?

## Method

`184_switch_review_before_after.py`:

- BANC is excluded throughout.
- Memberships come from `MCNS_validated_245_31types.csv` and
  `FAFB_validated_242_31types.csv`, restricted to the 13 s-CPDN3 groups
  (12 canonical + working `d3`), then overridden by
  `{dataset}_cd2_d1_annotation.csv` for the 28 working cd2/d3/d1 cells and the
  two f5→c1 cells.
- The move set is every MCNS/FAFB row of
  `sCPDN3_validation/outliers_supported.csv`: 3 MCNS + 9 FAFB = 12 cells.
  Each moves to its `best_other_group`.
- Soma side comes from the `_L`/`_R` suffix of the canonical `instance` (or
  `axis_label`); it matches the working annotation's `side` for all 28 cells.
- Balance rule: the move set is applied only if no s-CPDN3 group's |L − R|
  exceeds that dataset's pre-existing maximum imbalance; otherwise the script
  fails its gate.
- Heatmaps: square combined bodyId S submatrix (S = (Jaccard +
  (rank_union + 1)/2 + cosine)/3), ordered by group in the s-CPDN3 order,
  then L before R, then bodyId. Each panel carries a group-colour strip, a
  white-L/dark-R soma-side strip, colour-coded group labels, red numbered
  rails and guide lines plus diagonal outlines on moved cells, and a switch
  lane filled with the old group before and the new group after. The right key
  lists every move with old→new colour chips.
- This is a proposal: no annotation file is rewritten.

## Result

| dataset | cells | moves | max \|L−R\| before → after | sum \|L−R\| before → after |
|---|---:|---:|---:|---:|
| MCNS | 159 | 3 | 1 → 1 | 1 → 5 |
| FAFB | 157 | 9 | 3 → 2 | 13 → 11 |

All 12 moves pass the balance rule. MCNS has no group above a one-cell skew
(cd1, cd2, e1, e2; a2 was already at 1), so its total rises from 1 to 5 while
its maximum stays at 1. FAFB improves on both measures: c1→cd2 is balanced
2L+2R, leaving c1 and cd2 at 6L/6R each; a1→ab1 is 1L+1R; the remaining moves
are single-side.

Group sizes before → after:

| group | MCNS | FAFB |
|---|---:|---:|
| a1 | 22 → 22 | 22 → 20 |
| a2 | 9 → 9 | 10 → 9 |
| ab1 | 10 → 10 | 10 → 12 |
| b1 | 16 → 16 | 17 → 17 |
| bd1 | 6 → 6 | 8 → 8 |
| c1 | 16 → 16 | 16 → 12 |
| cd1 | 20 → 19 | 16 → 15 |
| cd2 | 8 → 9 | 8 → 12 |
| d3 | 10 → 10 | 8 → 9 |
| d1 | 10 → 10 | 10 → 10 |
| d2 | 8 → 8 | 7 → 8 |
| e1 | 10 → 11 | 12 → 13 |
| e2 | 14 → 13 | 13 → 12 |

Moves (negative margin = assigned mean below the destination mean):

| dataset | # | bodyId | side | old → new | margin |
|---|---|---:|---|---|---:|
| MCNS | 1 | 58554 | L | cd1 → d3 | −0.1318 |
| MCNS | 2 | 64828 | R | e2 → e1 | −0.0892 |
| MCNS | 3 | 75568 | L | d3 → cd2 | −0.0212 |
| FAFB | 1 | 720575940610128082 | R | a1 → ab1 | −0.1624 |
| FAFB | 2 | 720575940627299940 | R | c1 → cd2 | −0.1587 |
| FAFB | 3 | 720575940629548764 | L | c1 → cd2 | −0.1442 |
| FAFB | 4 | 720575940630152076 | L | cd1 → d3 | −0.1368 |
| FAFB | 5 | 720575940630642380 | L | a1 → ab1 | −0.1108 |
| FAFB | 6 | 720575940619354673 | R | e2 → e1 | −0.1088 |
| FAFB | 7 | 720575940606742027 | L | c1 → cd2 | −0.0726 |
| FAFB | 8 | 720575940624010829 | R | c1 → cd2 | −0.0568 |
| FAFB | 9 | 720575940620032276 | L | a2 → d2 | −0.0077 |

## Files

- `sCPDN3_switch_review/switch_moves.csv` — the 12 moves with side, margin,
  top-10 support and the old group's L/R counts.
- `group_lr_balance.csv` — every group's L/R before and after.
- `{MCNS,FAFB}_bodyid_order_{before,after}.csv` — heatmap order, membership
  and moved flags.
- Figures:
  `figures/cd2_d1_regrouping/sCPDN3_switch_review_{MCNS,FAFB}.png/svg`.
- `run_manifest.json` — bytes and SHA-256 for every output.

## Gates — all green

- 159 MCNS / 157 FAFB profiled cells; 12 moves (3 + 9).
- Every moved cell is present, and its current group equals the validation's
  assigned group.
- Soma side complete for every cell; no mismatch with the working annotation.
- Neuron counts preserved in every group; S submatrix symmetric with unit
  diagonal.
- Balance rule passes both datasets.
- PNG/SVG figures and all tables written.

## Caveats

- Proposal only. Applying the moves requires rerunning the working annotation
  update and, for canonical members, the 31-type production chain; `d3` is a
  working-only group and is not in the canonical 31-type table.
- The MCNS total imbalance rises from 1 to 5 even though the maximum stays at
  1; five groups carry a one-cell skew after the moves. This is unavoidable
  for single-side moves between even groups and is reported rather than
  hidden.
- The evidence is connectivity-only; no morphology was checked for these 12
  cells.
- The heatmap display clips S at 0.8 so the unit diagonal does not dominate;
  the matrix values themselves are unchanged.

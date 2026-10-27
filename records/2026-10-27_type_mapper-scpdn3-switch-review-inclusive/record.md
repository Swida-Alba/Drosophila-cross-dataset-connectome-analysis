# 2026-10-27 — inclusive s-CPDN3 move set: supported + switch-mean-only

## Question

What changes if the switch-mean-only cells are moved together with the
switch-supported cells (MCNS/FAFB only, BANC excluded), and does the expanded
set keep the left/right balance acceptable?

## Method

`185_switch_review_inclusive.py` imports the helpers of
`184_switch_review_before_after.py` and keeps its conventions (working
cd2/d3/d1 labels, combined bodyId S, soma side from the canonical `_L`/`_R`
suffix, same left/right rule).

The move set is every MCNS/FAFB row of `outliers_supported.csv` plus every
MCNS/FAFB row of `outliers.csv` with `status = switch-mean-only`:

- MCNS: 3 supported + 7 mean-only = 10 moves.
- FAFB: 9 supported + 4 mean-only = 13 moves.

Every move goes to its `best_other_group`. The two tiers are drawn separately:
red = supported (group mean and top-10 neighbours favour the move), orange =
mean-only (group mean favours it, the neighbours do not). The figure compares
three states — before / supported-only / supported+mean-only — with group
colour strips, soma-side strips, tier-coloured numbered rails and a key.
Annotations are not rewritten.

## Result

| dataset | moves | max \|L−R\| before → supported → inclusive | sum \|L−R\| |
|---|---:|---:|---:|
| MCNS | 10 (3 + 7) | 1 → 1 → 1 | 1 → 5 → 3 |
| FAFB | 13 (9 + 4) | 3 → 2 → 2 | 13 → 11 → 11 |

Both inclusive sets pass the rule (no group above its dataset's pre-existing
maximum). The MCNS total *improves* relative to the supported-only set because
the mean-only additions include contralateral partners: a1→ab1 (L+R),
c1→cd2 (L+R), cd1→bd1 (L+R), plus one e2→e1 (L). FAFB is unchanged overall:
the four mean-only moves are 2L+2R and replace existing skews.

Group sizes before → supported → inclusive:

| group | MCNS | FAFB |
|---|---:|---:|
| a1 | 22 → 22 → 20 | 22 → 20 → 17 |
| a2 | 9 → 9 → 9 | 10 → 9 → 9 |
| ab1 | 10 → 10 → 12 | 10 → 12 → 14 |
| b1 | 16 → 16 → 16 | 17 → 17 → 17 |
| bd1 | 6 → 6 → 8 | 8 → 8 → 8 |
| c1 | 16 → 16 → 14 | 16 → 12 → 11 |
| cd1 | 20 → 19 → 17 | 16 → 15 → 15 |
| cd2 | 8 → 9 → 11 | 8 → 12 → 12 |
| d3 | 10 → 10 → 10 | 8 → 9 → 10 |
| d1 | 10 → 10 → 10 | 10 → 10 → 11 |
| d2 | 8 → 8 → 8 | 7 → 8 → 8 |
| e1 | 10 → 11 → 12 | 12 → 13 → 13 |
| e2 | 14 → 13 → 12 | 13 → 12 → 12 |

Evidence behind the 11 mean-only moves: 8 have a top-10 majority for staying
(assigned support 0.6–0.8; FAFB a1→d3 has 0.8), and 3 are ties at 0.5. Their
margins run from −0.0077 to −0.1209. The full set also makes two cross-family
mean-only moves in FAFB (c1→d1, a1→d3) and a cd1→bd1 pair in MCNS.

Middle grounds measured on the same rule:

| option | moves | MCNS max / sum | FAFB max / sum |
|---|---:|---:|---:|
| supported only | 12 | 1 / 5 | 2 / 11 |
| supported + the 3 ties (top-10 0.5/0.5) | 15 | 1 / 5 | 2 / 11 |
| supported + mean-only margin ≤ −0.05 | 16 | **2** / 9 (fails) | 2 / 9 |
| supported + all mean-only | 23 | 1 / 3 | 2 / 11 |

The margin-selected option fails for MCNS because it keeps 80536
(cd1→bd1, L) but drops its balancing partner 55950 (cd1→bd1, R), so cd1 ends
8L/10R. This is why the mean-only tier should be treated as side pairs rather
than cherry-picked by margin.

## Files

- `sCPDN3_switch_review/inclusive/switch_moves_all.csv` — 23 moves with tier,
  side, margin and top-10 vote.
- `sCPDN3_switch_review/inclusive/group_lr_balance_all.csv` — every group's
  L/R/n and imbalance for before / supported / inclusive.
- `sCPDN3_switch_review/inclusive/scheme_summary.csv` — the balance summary.
- `sCPDN3_switch_review/inclusive/{MCNS,FAFB}_bodyid_order_{before,supported,inclusive}.csv`.
- `sCPDN3_switch_review/inclusive/README.md`.
- Figures:
  `figures/cd2_d1_regrouping/sCPDN3_switch_review_{MCNS,FAFB}_inclusive.png/svg`.
- `run_manifest.json` — bytes and SHA-256 for every output.

## Gates — all green

- 23 moves: 10 MCNS (3 supported + 7 mean-only), 13 FAFB (9 + 4).
- Every moved cell is profiled and its current group matches the validation.
- Neuron counts preserved; S submatrix symmetric with unit diagonal.
- Both inclusive sets pass the left/right rule.
- Tables and three-state figures written.

## Caveats

- Proposal only; annotations are unchanged. Applying either set requires
  rerunning the working annotation update; `d3` is working-only and absent
  from the canonical 31-type table.
- Mean-only evidence is weaker by construction: the local neighbour vote
  contradicts the move for 8 of 11 cells. In particular FAFB `617085504`
  (a1→d3, margin −0.031) has 0.8 assigned-neighbour support and crosses
  families.
- Full inclusion reshapes groups substantially (FAFB a1 22→17, c1 16→11,
  cd2 8→12, ab1 10→14); a boundary cell moved today can change the next
  validation round.
- The balance rule is dataset-max, not per-group non-worsening: FAFB d3 goes
  from 0 to 2 imbalance across the two schemes even though the dataset max
  falls from 3 to 2.
- Connectivity only; no morphology was checked for these cells.

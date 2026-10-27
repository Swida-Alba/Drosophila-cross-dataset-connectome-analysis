# 2026-10-27 — linker-ranked mean-only moves and MCNS/FAFB count balance

## Question

Sort the switch-mean-only cells by the per-neuron linker evidence and pick
the subset that best balances the per-group counts between MCNS and FAFB,
with BANC excluded and the 12 switch-supported moves fixed.

## Method

`186_linker_ranked_mean_only.py` (uses the 184 helpers).

Linker fields are read per neuron from the DROCAT neuron indexes:

- FAFB: `type` + `additional_type(s)`; every alternative is treated as an
  FAFB native type.
- MCNS: `type` + `flywireType`; these are the native MCNS types.

A **linker partner** is a clock cell in the other dataset whose native-type
set shares a non-coarse token (coarse `s-CPDN3A–E` tokens are excluded). Partner
groups are read **after the 12 supported moves** because that set is fixed.
Each mean-only cell is then classified:

- `select` — at least one partner already sits in the destination group.
- `optional` — no linker partner; the move is linker-unconstrained.
- `reject` — partners exist but none is in the destination group.

The selected moves are evaluated on the per-group count gap
Σ|n_MCNS(g) − n_FAFB(g)| and on the 184/185 left/right rule (no group above
its dataset's pre-existing maximum imbalance: MCNS 1, FAFB 3).

## Ranked decisions

| rank | decision | dataset | bodyId | side | old → new | margin | partners in destination | verdict |
|---:|---|---|---|---|---|---:|---:|---|
| 1 | select | MCNS | 77612 | L | a1 → ab1 | −0.0819 | 8/24 | supports destination |
| 2 | select | MCNS | 76624 | R | a1 → ab1 | −0.0167 | 8/24 | supports destination |
| 3 | select | MCNS | 60330 | R | c1 → cd2 | −0.0574 | 4/4 | supports destination |
| 4 | select | MCNS | 105610 | L | c1 → cd2 | −0.0190 | 4/4 | supports destination |
| 5 | select | MCNS | 144835 | L | e2 → e1 | −0.0345 | 1/13 | supports destination |
| 6 | optional | MCNS | 80536 | L | cd1 → bd1 | −0.1209 | 0/0 | no link |
| 7 | optional | MCNS | 55950 | R | cd1 → bd1 | −0.0339 | 0/0 | no link |
| 8 | reject | FAFB | 720575940612148210 | R | a1 → ab1 | −0.0823 | 0/12 | partners stay |
| 9 | reject | FAFB | 720575940626212178 | R | a1 → ab1 | −0.0227 | 0/12 | partners stay |
| 10 | reject | FAFB | 720575940645800739 | L | c1 → d1 | −0.0337 | 0/2 | partners stay |
| 11 | reject | FAFB | 720575940617085504 | L | a1 → d3 | −0.0311 | 0/12 | partners stay |

Why the directions differ:

- MCNS `SMP228` cells carry **both** `CB1791` and `CB3118`. The FAFB cells with
  `CB1791` are in a1, but the FAFB `CB3118` cells are in ab1, so 8 of 24
  partners sit in the destination — the MCNS a1→ab1 moves are linker-supported.
- FAFB a1 cells carry `CB1791` and `DN3A` but not `CB3118`; all 12 MCNS
  partners remain a1, so the FAFB a1→ab1 and a1→d3 moves are rejected.
- MCNS `SMP221` cells carry `CB2568`; all four FAFB `CB2568` cells are moved
  c1→cd2 by the fixed supported set, so the MCNS c1→cd2 moves are fully
  supported.
- MCNS `SLP266` carries `CB2901`; 12 FAFB partners stay e2 and one is moved
  e2→e1 by the supported set, so the e2→e1 move has weak support (1/13).
- `CB4091` has no FAFB linker partner in either dataset; the cd1→bd1 pair is
  unconstrained and is assessed on connectivity only. It is also the only
  pair that reaches the lower count gap.

## Count balance

| scheme | total moves | Σ\|MCNS−FAFB\| | max gap | MCNS L/R max/sum | FAFB L/R max/sum |
|---|---:|---:|---:|---:|---:|
| before | 0 | 14 | 4 | 1/1 | 3/13 |
| supported | 12 | 22 | 4 | 1/5 | 2/11 |
| linker-supported (5) | 17 | 12 | 4 | 1/3 | 2/11 |
| balance-max (7) | 19 | **8** | **2** | 1/3 | 2/11 |
| full inclusive (11) | 23 | 14 | 3 | 1/3 | 2/11 |

`balance-max` = the 5 linker-supported moves + the 2 unlinked CB4091 moves.

Counts after balance-max:

| group | MCNS | FAFB | gap |
|---|---:|---:|---:|
| a1 | 20 | 20 | 0 |
| a2 | 9 | 9 | 0 |
| ab1 | 12 | 12 | 0 |
| b1 | 16 | 17 | −1 |
| bd1 | 8 | 8 | 0 |
| c1 | 14 | 12 | +2 |
| cd1 | 17 | 15 | +2 |
| cd2 | 11 | 12 | −1 |
| d3 | 10 | 9 | +1 |
| d1 | 10 | 10 | 0 |
| d2 | 8 | 8 | 0 |
| e1 | 12 | 13 | −1 |
| e2 | 12 | 12 | 0 |

The remaining gap (8) is structural under the fixed supported set: c1 +2 and
cd1 +2 come from the supported asymmetry, and the small ±1 gaps (b1, cd2, d3,
e1) cannot be closed by the available mean-only cells. The floor is 2 because
the populations have 159 and 157 cells. Moving the 4 FAFB mean-only cells
raises the gap back to 14, so the full inclusive set is worse than the
supported-only set on this objective.

## Files

- `sCPDN3_switch_review/linker_balance/mean_only_ranked.csv` — the sorted
  table with native types, linker tokens, partner groups and verdicts.
- `linker_partners.csv` — one row per (cell, partner group).
- `group_counts.csv`, `group_gaps.csv`, `scheme_summary.csv`.
- `README.md`.
- Figures:
  `figures/cd2_d1_regrouping/sCPDN3_mean_only_linker_balance.png/svg` (counts,
  gap by scheme, per-group gap change) and
  `sCPDN3_mean_only_linker_evidence.png/svg` (partner evidence per cell).
- `run_manifest.json` — bytes and SHA-256 for every output.

## Gates — all green

- 11 mean-only cells scored; verdicts 5 select / 2 optional / 4 reject.
- Partner groups read after the 12 fixed supported moves; only clock cells
  count as partners.
- Cell counts preserved (159 MCNS / 157 FAFB); gap sums 14 → 22 → 12 → 8 → 14.
- Both selected schemes pass the left/right rule.
- All tables and both figures written.

## Caveats

- The link is **name-level and many-to-one**, not a bodyId homolog pairing: 12
  FAFB cells can share the same MCNS partner type. A shared alternative type is
  evidence of correspondence, not proof.
- Partner groups are state-dependent: if a rejected FAFB move were made
  together with its MCNS partners, the link could become consistent, but the
  count balance would get worse.
- `CB4091` is unlinked in this mapper view; its pair is connectivity-only and
  optional. `80536` is the strongest mean-only margin (−0.121) but cannot move
  alone without breaking MCNS cd1's L/R balance (2 > 1).
- The 12 supported moves are fixed and are the main source of the remaining
  gap; reducing it below 8 requires revisiting that set, not adding more
  mean-only cells.
- Connectivity-only margins; no morphology was checked. `d3` is working-only
  and absent from the canonical 31-type table.
- Proposal only: annotations are unchanged.

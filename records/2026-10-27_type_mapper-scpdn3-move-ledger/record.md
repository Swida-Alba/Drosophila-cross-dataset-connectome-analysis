# 2026-10-27 — consolidated ledger of moved s-CPDN3 neurons

## Question

List every neuron moved across the working s-CPDN3 regrouping rounds so far,
including moves that were later reverted.

## Method

`192_move_ledger.py` reads the generation annotation tables and move files and
writes two tables:

- `move_events.csv` — one row per event: the pre-round f5→c1 adjustment, the
  19 generation-1 balance-max moves, the 3 generation-2 reverts and the 3
  generation-3 robustness moves.
- `moved_neurons.csv` — one row per distinct cell, with baseline group,
  current group, event history, tier, status and notes.

Baselines: **pre-round** is the working grouping before the balance-max
rounds (f5 already in c1); **pre-f5** is the earlier f5 state (f5 in d1).
Group merges and renames are label-level and are not counted as neuron moves.

## Result

**24 distinct cells** have been moved at any stage:

| status | cells | detail |
|---|---:|---|
| current | 19 | 9 MCNS + 10 FAFB; net moved vs the pre-round baseline |
| reverted | 3 | MCNS 64828, MCNS 144835, FAFB 720575940619354673; back in e2 |
| pre-round | 2 | FAFB f5→c1: 720575940617643092, 720575940645800739 |

Net changes: **19** against the pre-round baseline, **21** against the
pre-f5 baseline. Total events: **27** (2 f5 + 19 gen 1 + 3 reverts + 3 gen 3).

Tier breakdown of the 24 cells: 12 supported (10 current, 2 reverted),
7 mean-only (6 current, 1 reverted), 3 robustness, 2 pre-round f5.

Notes:

- FAFB 720575940645800739 (f5) was proposed for c1→d1 in the mean-only round
  but rejected; it remains c1.
- FAFB 720575940612148210 was a rejected mean-only a1→ab1 candidate in gen 1
  and was moved a1→ab1 in the gen-3 robustness round.
- The three reverted cells are included in the “moved at any stage” count but
  contribute no net move.

## Files

- `move_ledger/moved_neurons.csv` — the 24-cell summary.
- `move_ledger/move_events.csv` — the 27-event history.
- `move_ledger/README.md` — the same tables in readable form.
- `move_ledger/run_manifest.json` — bytes and SHA-256.
- Script: `192_move_ledger.py`.

## Gates — all green

- 24 distinct cells; status counts 19 current / 3 reverted / 2 pre-round.
- Net moves 21 vs pre-f5 and 19 vs pre-round.
- Direct difference check: 19 cells differ between the pre-round and gen-3
  tables; 3 differ between gen-2 and gen-3; the three gen-1 reverts restore
  e2.
- No duplicate (dataset, bodyId, epoch) event.

## Caveats

- The counts depend on the baseline: 19 vs pre-round, 21 vs pre-f5. The
  balance-max series starts from the pre-round state.
- Reverted cells were moved and undone; they are listed with `status=reverted`
  and `net_moved=0`.
- FAFB bodyIds are full 18-digit strings in the CSV.
- This ledger reports the working grouping only; the canonical 31-type
  production is unchanged.

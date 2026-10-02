# smp227: does connectivity still put the six male-CNS `SMP227` neurons where they are assigned?

**Date** 2026-10-02 · **Script** `analysis/17_smp227_connectivity_check.py --stamp smp227_3`
**Backend** DROCAT `src/comparison/profile_comparator.py :: ConnectivityProfileComparer`,
`aggregation_level='custom'` · **Dataset** `male-cns:v1.0`

## Question

`SMP227` is one male-CNS `type` name covering six neurons, and the FAFB→male-CNS mapping splits it:
`100133`/`84060` are claimed by `s-CPDN3B`, `124307`/`42274`/`94735` by `s-CPDN3D`, and `105297` is in
no adopted flow at all — it sits in all three pools, and was annotated `s-CPDN3B` today on
find-homologs evidence (`user_data/mcns_mapped_type_annotations.csv`). Question: re-run the
connectivity comparison inside male-CNS and see whether those six still land where they are placed.

## Method

Three reference groups are built from the neurons the mapping claims for each type, with **all six
SMP227 neurons held out** (an SMP227 neuron inside its own reference group would pull that group's
mean toward itself). Each reference group then **lends five of its claimed non-SMP227 members as
control probes**, so the readout can be calibrated: a metric that cannot recover a known assignment
may not adjudicate an unknown one. The six SMP227 neurons and the fifteen controls are profiled as
single-member groups beside the three references — 24 groups, 64 neurons.

Parameters match the 09-24 run behind `mcns_double_claimed_assignments.csv` exactly
(`top_k 25, top_m 5, min_synapse_threshold 3, direction both`), so the two are like-for-like.

| | |
| --- | --- |
| reference groups (held out) | `s-CPDN3B` 15 · `s-CPDN3C` 11 · `s-CPDN3D` 17 |
| removed as SMP227 | 84060, 100133 (B) · none (C) · 42274, 94735, 124307 (D) |
| controls | 5 per type, the lowest bodyIds, out of their own group |
| matrices read | 15 group×group + 15 bodyId×bodyId + 15 type-avg, 5 metrics × 3 directions |
| run folder | `data/raw/profiling/profiling_MCNS_ref_s-CPDN3B_etc_20261002_202832/` (136 files, 11.4 MB, ignored) |

**A view counted twice is not two views.** DROCAT's own `type_avg_bodyid` matrices fold the same
neuron pairs this script averages by hand: compared row for row over 315 cells, **max
|difference| = 0.00e+00 and the argmax agrees 100%**, so `type_avg` is dropped and the verdict is
scored on the two genuinely different estimators — `group` (probe vs pooled reference profile) and
`pair_mean` (probe vs each reference neuron, then averaged).

## Calibration: what these metrics can tell apart

Pooled over all 30 cells per view (5 controls × 15 cells = 75 reads per type):

| view | claimed | correct | resolution | argmax lands |
| --- | --- | --- | --- | --- |
| `group` | `s-CPDN3B` | 73/75 | 0.973 | B .961 · C .033 · D .007 |
| `group` | `s-CPDN3C` | 75/75 | 1.000 | B .007 · C .987 · D .007 |
| `group` | `s-CPDN3D` | 43/75 | 0.573 | B .007 · **C .425** · D .569 |
| `pair_mean` | `s-CPDN3B` | 75/75 | 1.000 | B .987 · C .007 · D .007 |
| `pair_mean` | `s-CPDN3C` | 75/75 | 1.000 | B .007 · C .987 · D .007 |
| `pair_mean` | `s-CPDN3D` | 45/75 | 0.600 | B .007 · **C .399** · D .595 |

The asymmetry is the whole story of this part of the map: **B and C are cleanly separable from
everything, and D is not** — four in ten of the *known* D neurons score against C better than against
their own type. 32 of the 90 type-cells miss at least one control and all but two of those misses
involve a D neuron landing on C. So "this neuron matches `s-CPDN3C` best" is nearly meaningless on
its own, and the hard comparison here is D-against-C, not any-against-B. A probe is therefore called
by multinomial log-likelihood under its own view's three control distributions, which is what turns
a plurality for C into the weak reading it actually is.

## Verdict

`n_cells` = 30 per probe (2 views × 15 metric/direction cells); votes are the raw argmax counts, the
call is the calibrated one.

| bodyId | instance | mapper says | label today | `group` votes | `pair_mean` votes | call | logBF vs next | label holds? |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 100133 | SMP227_R | claimed B | `s-CPDN3B` | B9 C2 D4 | B8 C6 D1 | **B** | 21.9 / 10.1 | yes |
| 84060 | SMP227_L | claimed B | `s-CPDN3B` | B10 C3 D2 | B10 C5 D0 | **B** | 33.3 / 25.1 | yes |
| 124307 | SMP227_L | claimed D | `s-CPDN3D` | B1 C4 D10 | B0 C7 D8 | **D** | 41.3 / 29.8 | yes |
| 42274 | SMP227_L | claimed D | `s-CPDN3D` | B1 C5 D9 | B2 C7 D6 | **D** | 36.0 / 20.8 | yes |
| 94735 | SMP227_R | claimed D | `s-CPDN3D` | B2 C6 D7 | B4 C7 D4 | **D** | 26.2 / 11.7 | yes |
| **105297** | SMP227_R | pooled B;C;D | `s-CPDN3B` (annotated) | B3 C3 D9 | B3 C6 D6 | **D** | 32.9 / 21.7 | **no** |

**Five of the six hold, and the sixth does not.** The two views agree on all six calls, and the five
neurons the mapper itself claims are recovered with log Bayes factors of 10–41 over the runner-up.
`105297` — the one annotated `s-CPDN3B` today — reads **`s-CPDN3D`** in both views, and `s-CPDN3D` is
one of the three types whose pool it already sits in, so this is not a new type, it is the same answer
its three siblings got. Its 30-cell pattern (9 D / 3 C / 3 B group; 6/6/3 pair) is the D pattern (a
known-D neuron lands D 60%, C 40%, B ~0%), and it is nothing like a known-B neuron (B 98.7%).

Not unanimous per metric, and that is worth naming: on the two `jaccard` views `105297` leans B
(3 of 6 cells), while `rank_corr` and `rank_corr_union` call D (D 8/9 and 7/9 including the dropped
duplicate view). `rank_corr_union` is the family the annotation's homolog evidence was quoted from,
and here it prefers D over B by a wide margin (e.g. group/overall +0.1041 vs −0.0255). The two are not
the same query — that run compared `105297` against **FAFB** pools of 6/12/15 neurons, this one against
**male-CNS** reference groups — so it is a counter-reading, not a refutation of the same number.

## Is `SMP227` even one unit?

Its own 15 pairs' mean similarity is compared with each reference group's internal pair mean on the
same bodyId matrices (`smp227_context.csv`): **SMP227 is more cohesive than any of the three FAFB
types in 10 of 15 cells** (e.g. cosine/downstream 0.728 against 0.365 / 0.288 / 0.286). The five
exceptions are all `upstream`. So the name marks a tight connectivity cluster by its own lights, and
the FAFB type pools that claim it are looser than it is — which is the context in which the mapper's
B/C/D split of these six should be read.

## Decisions

- The claim set is untouched: `105297` is pooled, not claimed, so B stays 204 and no downstream
  artifact moves. This run bears only on the `custom_annotation` written today.
- **`s-CPDN3B` for `105297` now has measured counter-evidence and stands as an open decision**, not a
  settled annotation. Flipping it changes `data/clock_native_and_mapper/MCNS_native_and_mapper.csv`
  and the table it is read into; it would not change any count on deck page 4.
- `RESOLUTION_FLOOR` was tried first as a gate (drop cells that resolve below half) and **removed**:
  every cell cleared 0.73, so a gate that never bites is not a guard. The per-type calibration above
  replaced it and is what the calls are scored against.

## Provenance

DROCAT `4ec8480` on `v4.5.0`, `drocat_dirty: true` — but measured rather than assumed: `git status
--porcelain -uno` is **empty**, i.e. every tracked file matches HEAD, and the flag is set only by two
untracked directories (`build/`, `dist/`); none of the 26 modules this run loaded from inside DROCAT
resolves under either. So the code that produced these numbers is committed, which is what §5's caveat
is about — the flag itself stays true, and per §5 this record is **working, not quotable**, until
either the flag's rule is amended to ignore untracked paths or the run is repeated from a clone
without `build/` and `dist/`.

## Next

Supersede the two attempts that led here (`smp227_1`, built without controls, and `smp227_2`, whose
verdict was a raw vote count before calibration) into `archive/2026-10-02_pre-smp227_3/`, together with
the no-controls run folder. Then decide `105297`: keep `s-CPDN3B` with this record cited against it, or
re-annotate to `s-CPDN3D` — where the connectivity inside male-CNS, three of its four named siblings,
and the pool it sits in all agree.

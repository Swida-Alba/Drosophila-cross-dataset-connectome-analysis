# smp227: does connectivity still put the six male-CNS `SMP227` neurons where they are assigned?

**Date** 2026-10-02 · **Script** `analysis/17_smp227_connectivity_check.py --stamp smp227_4`
**Backend** DROCAT `src/comparison/profile_comparator.py :: ConnectivityProfileComparer`,
`aggregation_level='custom'` · **Dataset** `male-cns:v1.0`
**Second instrument** the tracked find-homologs run at
`data/raw/homologs/homologs_MCNS_to_FAFB_100133_105297_124307_94735_84060_42274_20260926_184810/`
**Provenance** DROCAT `0f57036`, **`drocat_dirty: false`** — quotable under §5, see the last section.
**Companion** `records/2026-10-02_profiling-smp227-morphology-morph1/` (the same six read by arbor).

## Question

`SMP227` is one male-CNS `type` name covering six neurons. The FAFB→male-CNS mapping **claims two for
`s-CPDN3B`** (`100133`, `84060`) **and three for `s-CPDN3D`** (`124307`, `42274`, `94735`), and
**`s-CPDN3C` claims none** — its pair row carries 0 claimed ids and names all six only in its pool.
The sixth, `105297`, is claimed by nobody: it sits in all three pools, and was annotated `s-CPDN3B`
today on its find-homologs ranking (`user_data/mcns_mapped_type_annotations.csv`). Question: does
connectivity agree with those five placements, and where does it put the sixth?

## Method

Three reference groups from the neurons the mapping claims for each type, with **all six SMP227
neurons held out** — inside its own group, an SMP227 neuron pulls that group's mean toward itself.
Each group **lends five of its claimed non-SMP227 members as control probes**, so every
metric/direction cell is asked how often it recovers a *known* assignment before it adjudicates an
unknown one. 24 groups, 64 neurons. Parameters match the 09-24 run behind
`mcns_double_claimed_assignments.csv` (`top_k 25, top_m 5, min_synapse_threshold 3, direction both`).

| | |
| --- | --- |
| reference groups (held out) | `s-CPDN3B` 15 · `s-CPDN3C` 11 · `s-CPDN3D` 17 |
| removed as SMP227 | 84060, 100133 (B) · none (C) · 42274, 94735, 124307 (D) |
| controls | 5 per type, lowest bodyIds, out of their own group |
| matrices read | 15 group×group + 15 bodyId×bodyId + 15 type-avg, 5 metrics × 3 directions |
| run folder | `data/raw/profiling/profiling_MCNS_ref_s-CPDN3B_etc_20261002_211539/` (ignored) |

**A view counted twice is not two views.** DROCAT's `type_avg_bodyid` fold was compared row for row
against this script's own per-group member mean: 315 rows, **max |difference| 0.00e+00, argmax
agreement 100%**, so `type_avg` is dropped and only `group` (probe vs the pooled reference profile)
and `pair_mean` (probe vs each reference neuron, averaged) score a probe. `n_cells` = 30 per probe.

## Instrument 1: intra-male-CNS connectivity, calibrated

Pooled over all cells, where a control's argmax lands (75 reads per type per view):

| view | claimed | resolution | argmax distribution |
| --- | --- | --- | --- |
| `group` | `s-CPDN3B` | 73/75 = 0.973 | B .961 · C .033 · D .007 |
| `group` | `s-CPDN3C` | 75/75 = 1.000 | B .007 · C .987 · D .007 |
| `group` | `s-CPDN3D` | 43/75 = 0.573 | B .007 · **C .425** · D .569 |
| `pair_mean` | `s-CPDN3B` | 75/75 = 1.000 | B .987 · C .007 · D .007 |
| `pair_mean` | `s-CPDN3C` | 75/75 = 1.000 | B .007 · C .987 · D .007 |
| `pair_mean` | `s-CPDN3D` | 45/75 = 0.600 | B .007 · **C .399** · D .595 |

**B and C separate cleanly; D does not.** 32 of the 90 type-cells miss at least one control: 30 are
`s-CPDN3D` rows and their **62 wrong reads go to C, none to B**; the other 2 are `s-CPDN3B` rows whose
erring control also went to C. So a plurality for C says almost nothing, the hard comparison here is
D-against-C, and probes are called by multinomial log-likelihood under their own view's control
distributions rather than by vote count.

| bodyId | claimed by | `group` votes B/C/D | `pair_mean` votes | call | logBF vs next | agrees |
| --- | --- | --- | --- | --- | --- | --- |
| 100133 | B | 9/2/4 | 8/6/1 | **B** | 21.9 / 10.1 | yes |
| 84060 | B | 10/3/2 | 10/5/0 | **B** | 33.3 / 25.1 | yes |
| 124307 | D | 1/4/10 | 0/7/8 | **D** | 41.3 / 29.8 | yes |
| 42274 | D | 1/5/9 | 2/7/6 | **D** | 36.0 / 20.8 | yes |
| 94735 | D | 2/6/7 | 4/7/4 | **D** | 26.2 / 11.7 | yes |
| **105297** | — | **3/3/9** | **3/6/6** | **D** | 32.9 / 21.7 | n/a |

Both views agree on all six calls and the five claimed neurons are recovered at log Bayes factors
10.1–41.3. For `105297` per metric (of 6 cells, B/C/D): `rank_corr` 1/0/5, `rank_corr_union` 0/1/5,
`cosine` 0/4/2, `weighted_jaccard` 2/3/1, and only `jaccard` leans B (3/1/2).

## Instrument 2: the cluster's own substructure — no FAFB, no claim block

The strongest read here uses nothing but the six neurons' mutual connectivity (`smp227_siblings.csv`):
each neuron's mean similarity to the **B-side** (two claimed B) against its mean to the **D-side**
(three claimed D), over 15 cells.

| bodyId | claimed | mean vs B-side | mean vs D-side | gap | cells |
| --- | --- | --- | --- | --- | --- |
| 100133 | B | 0.4095 | 0.0744 | +0.335 | B 14 / D 1 |
| 84060 | B | 0.4095 | 0.0970 | +0.313 | B 15 / D 0 |
| 124307 | D | 0.0267 | 0.5068 | −0.480 | D 15 |
| 42274 | D | 0.1846 | 0.4842 | −0.300 | D 13 / B 2 |
| 94735 | D | 0.0458 | 0.4532 | −0.407 | D 14 / B 1 |
| **105297** | — | 0.2030 | **0.3130** | **−0.110** | D 11 / B 4 |

Two things fall out. The mapper's 2-vs-3 partition is **reproduced by a route that never saw FAFB**:
by the mean over cells all five claimed neurons land on their own side (5/5) — per cell it is not
noiseless (`100133` one D-cell, `42274` two B-cells, `94735` one), which is why both the means and the
cell counts are shown rather than a vote. And `105297` sits on the **D** side with the smallest gap in
the cluster (0.110 against 0.300–0.480), i.e. it is the least committed neuron of the six.

## Instrument 3: the FAFB-facing line the annotation rests on

Re-read from the tracked run rather than from the curated string, and the cited numbers are exact:
best `rank_union` partner `s-CPDN3B` **−0.1839** (`SMP.2022`, jaccard 0.2500, cosine 0.5692, pool
n=6) > `s-CPDN3D` **−0.3406** (`SMP.2160`, n=12) > `s-CPDN3C` **−0.3868** (`SMP.2190`, n=15).

Stronger for B than this record's first draft conceded: B also wins on **top-3 mean** (−0.2587 vs D
−0.3830) and **mean** (−0.3959 vs −0.5419), and B has the *smallest* partner pool — the bias a max
borrows from larger pools runs against B and B wins anyway. But scored against the adopted claims in
this same cluster (`smp227_fafb_homologs.csv`) it is not clean:

| bodyId | claimed | by_max | ✓ | by_top3mean | ✓ | by_mean | ✓ |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 100133 | B | B | ✓ | B | ✓ | B | ✓ |
| 84060 | B | B | ✓ | B | ✓ | B | ✓ |
| 124307 | D | D | ✓ | D | ✓ | **B** | ✗ |
| 42274 | D | **B** | ✗ | D | ✓ | **B** | ✗ |
| 94735 | D | D | ✓ | D | ✓ | D | ✓ |
| 105297 | — | B | | B | | B | |

4/5 by the max the annotation quotes, 5/5 by top-3 mean, 3/5 by mean — and **every failure is a
D-claimed neuron pulled to B**, the same direction as the disagreement about `105297`. `42274` is the
known case: its best FAFB partner is a B neuron (−0.0222 vs −0.0712) while the cluster's own structure
places it firmly D (0.4842 vs 0.1846, 13/15 cells).

## Is `SMP227` one unit?

Its 15 internal pairs' mean similarity beats every reference group's internal pair mean in **10 of 15
cells** (cosine/downstream 0.7282 vs 0.3647 / 0.2881 / 0.2861); the 5 exceptions are all `upstream`.
The name marks a real cluster, and inside it there is a B-side and a D-side — which is what makes the
sixth neuron worth adjudicating.

## Reading, and the decision

Connectivity says **D** for `105297`, twice over and with the calibration to back it (instrument 1
recovers 5/5 known probes, instrument 2 5/5 known sides). The FAFB-facing ranking says **B** on all
three summaries while being wrong on one of five known cases in the same cluster.

`18` then measured the same six by **arbor**, and morphology says B — 5/5 on the same sibling test
(`105297` at 0.6540 vs B-side against 0.6012 vs D-side), while against the claim blocks morphology
cannot see D at all (1/5 controls). So the decision this record first recommended — flip `105297` to
`s-CPDN3D` — is **withdrawn**: the two phenotypes disagree about this one neuron, arbor pointing at B
and connectome at D, and both are accurate on the five known cases.

**Revised recommendation: keep `s-CPDN3B`, and state the conflict in the note beside it.** The label
is a FAFB `type` name, the FAFB-facing evidence and the anatomy agree on B, and the D readings come
from resemblance to male-CNS peers — which propagates the mapper's partition rather than testing it.
`105297` should be carried as the one neuron of the six whose connectome and arbor sit on different
sub-blocks, with its two gaps (0.110 connectivity, 0.053 morphology) both the smallest in the cluster.
Not applied: `user_data/` is read-only to analysis scripts and this is a curation call. Nothing moves
either way — `105297` is pooled, not claimed, so B stays 204.

## Corrections made while re-inspecting

- `ARTIFACT_INDEX.md` §2.8 said the six "go three ways (`s-CPDN3D` 3 / `s-CPDN3B` 2 / `s-CPDN3C` 1)".
  **`s-CPDN3C` claims 0 of them** — the "1" double-counted `105297`'s three-pool list. Fixed.
- An early draft of this record quoted `rank_corr`/`rank_corr_union` votes as "8/9 and 7/9", which
  counted the duplicated `type_avg` view. Over the two real views it is **5/6 and 5/6**.
- The FAFB-facing line was first dismissed as "a counter-reading" without recomputation. Measured, it
  is both stronger for B (three summaries, pool-size bias against it) and weaker where it matters
  (4/5 on known cases, all errors in the same direction). Instrument 3 replaced that paragraph.
- `RESOLUTION_FLOOR` was tried first as a gate and **removed**: every cell cleared 0.73, so a gate
  that never bites is not a guard. The per-type calibration replaced it.

## Provenance, and why this run is quotable when `smp227_3` was not

`smp227_3` ran at DROCAT `4ec8480` with `drocat_dirty: true`, set by two untracked directories while
every tracked file matched HEAD — so §5 graded it working, not quotable. This run repeats it on
`0f57036` with a **clean** tree, and the two are **identical where it matters**: all eight result
CSVs are byte-for-byte equal (`cmp`: best_match, calibration, calls, context, homologs, resolution,
siblings, verdict) and the manifests differ only in `stamp` and `run_dir`. That closes §8's named
trap from the other side — a dirty flag on a compose does not earn quotability, and a clean re-run
that reproduces byte-identically does. The superseded `smp227_3` folder and its run folder are under
`archive/2026-10-02_pre-smp227_4/`.

## Next

State the conflict in `user_data/mcns_mapped_type_annotations.csv`'s note (a curation call), then
re-run `16` if the label itself is ever changed. `analysis/19` is not needed: `17` and `18` together
answer the question, and the answer is that the two phenotypes part on this one neuron.

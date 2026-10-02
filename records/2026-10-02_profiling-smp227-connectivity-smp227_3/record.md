# smp227: does connectivity still put the six male-CNS `SMP227` neurons where they are assigned?

**Date** 2026-10-02 · **Script** `analysis/17_smp227_connectivity_check.py --stamp smp227_3`
**Backend** DROCAT `src/comparison/profile_comparator.py :: ConnectivityProfileComparer`,
`aggregation_level='custom'` · **Dataset** `male-cns:v1.0`
**Second instrument** the tracked find-homologs run at
`data/raw/homologs/homologs_MCNS_to_FAFB_100133_105297_124307_94735_84060_42274_20260926_184810/`

## Question

`SMP227` is one male-CNS `type` name covering six neurons. The FAFB→male-CNS mapping **claims two of
them for `s-CPDN3B`** (`100133`, `84060`) **and three for `s-CPDN3D`** (`124307`, `42274`, `94735`),
and **`s-CPDN3C` claims none** — its pair to `SMP227` carries 0 claimed ids while its pool names all
six. The sixth neuron, `105297`, is claimed by nobody: it sits in all three pools, and today it was
annotated `s-CPDN3B` on its find-homologs ranking
(`user_data/mcns_mapped_type_annotations.csv`). Question: does connectivity agree with those five
placements, and where does it put the sixth?

## Method

Three reference groups from the neurons the mapping claims for each type, with **all six SMP227
neurons held out** — inside its own group, an SMP227 neuron would pull that group's mean toward
itself. Each group then **lends five of its claimed non-SMP227 members as control probes**, so every
metric/direction cell can be asked how often it recovers a *known* assignment before it is allowed to
adjudicate an unknown one. 24 groups, 64 neurons. Parameters match the 09-24 run behind
`mcns_double_claimed_assignments.csv` (`top_k 25, top_m 5, min_synapse_threshold 3, direction both`),
so the two are like-for-like.

| | |
| --- | --- |
| reference groups (held out) | `s-CPDN3B` 15 · `s-CPDN3C` 11 · `s-CPDN3D` 17 |
| removed as SMP227 | 84060, 100133 (B) · none (C) · 42274, 94735, 124307 (D) |
| controls | 5 per type, lowest bodyIds, out of their own group |
| matrices read | 15 group×group + 15 bodyId×bodyId + 15 type-avg, 5 metrics × 3 directions |
| run folder | `data/raw/profiling/profiling_MCNS_ref_s-CPDN3B_etc_20261002_202832/` (136 files, 11.4 MB, ignored) |

**A view counted twice is not two views.** DROCAT's `type_avg_bodyid` matrices fold the same neuron
pairs this script averages by hand: compared row for row over 315 cells, **max |difference|
= 0.00e+00, argmax agreement 100%**, so `type_avg` is dropped and only `group` (probe vs the pooled
reference profile) and `pair_mean` (probe vs each reference neuron, then averaged) score a probe.
`n_cells` = 30 per probe below = 2 views × 15 cells.

## Instrument 1: intra-male-CNS profiling, calibrated

Pooled over all cells, where a control's argmax lands (75 reads per type per view):

| view | claimed | resolution | argmax distribution |
| --- | --- | --- | --- |
| `group` | `s-CPDN3B` | 73/75 = 0.973 | B .961 · C .033 · D .007 |
| `group` | `s-CPDN3C` | 75/75 = 1.000 | B .007 · C .987 · D .007 |
| `group` | `s-CPDN3D` | 43/75 = 0.573 | B .007 · **C .425** · D .569 |
| `pair_mean` | `s-CPDN3B` | 75/75 = 1.000 | B .987 · C .007 · D .007 |
| `pair_mean` | `s-CPDN3C` | 75/75 = 1.000 | B .007 · C .987 · D .007 |
| `pair_mean` | `s-CPDN3D` | 45/75 = 0.600 | B .007 · **C .399** · D .595 |

**B and C separate cleanly from everything; D does not.** 32 of the 90 type-cells miss at least one
control: 30 of those are `s-CPDN3D` rows, and their **62 wrong reads go to C, none to B**; the
remaining 2 cells are `s-CPDN3B` rows whose single erring control also went to C. So a plurality for
C says almost nothing, the hard comparison in this corner is D-against-C, and a probe is called by
multinomial log-likelihood under its own view's control distributions rather than by vote count.

| bodyId | claimed by | `group` votes B/C/D | `pair_mean` votes | call | logBF vs next | agrees |
| --- | --- | --- | --- | --- | --- | --- |
| 100133 | B | 9/2/4 | 8/6/1 | **B** | 21.9 / 10.1 | yes |
| 84060 | B | 10/3/2 | 10/5/0 | **B** | 33.3 / 25.1 | yes |
| 124307 | D | 1/4/10 | 0/7/8 | **D** | 41.3 / 29.8 | yes |
| 42274 | D | 1/5/9 | 2/7/6 | **D** | 36.0 / 20.8 | yes |
| 94735 | D | 2/6/7 | 4/7/4 | **D** | 26.2 / 11.7 | yes |
| **105297** | — | **3/3/9** | **3/6/6** | **D** | 32.9 / 21.7 | n/a |

Both views agree on all six calls and the five claimed neurons are recovered with log Bayes factors
of 10.1–41.3. Per metric for `105297` (of 6 cells each, B/C/D): `rank_corr` 1/0/5,
`rank_corr_union` 0/1/5, `cosine` 0/4/2, `weighted_jaccard` 2/3/1, and only `jaccard` leans B (3/1/2).
`rank_corr_union` is the family the annotation quotes, and it prefers D here — but that is a different
query from the homolog run's (see instrument 3's caveat).

## Instrument 2: the cluster's own substructure — no FAFB, no claim block

The strongest read here uses nothing but the six neurons' mutual connectivity. Each one's mean
similarity to the **B-side** neurons (the two claimed B) is compared with its mean to the **D-side**
(three claimed D), from the bodyId-level matrices (`smp227_siblings.csv`):

| bodyId | claimed | mean vs B-side (2) | mean vs D-side (3) | gap | cells |
| --- | --- | --- | --- | --- | --- |
| 100133 | B | 0.4095 | 0.0744 | +0.335 | B 14 / D 1 |
| 84060 | B | 0.4095 | 0.0970 | +0.313 | B 15 / D 0 |
| 124307 | D | 0.0267 | 0.5068 | −0.480 | D 15 |
| 42274 | D | 0.1846 | 0.4842 | −0.300 | D 13 / B 2 |
| 94735 | D | 0.0458 | 0.4532 | −0.407 | D 14 / B 1 |
| **105297** | — | 0.2030 | 0.3130 | **−0.110** | **D 11 / B 4** |

Two things fall out. First, **the mapper's 2-vs-3 partition is reproduced by a route that never saw
FAFB**: taking each neuron's mean over the 15 cells, the two B-claimed are closer to each other by
~0.32 (gaps +0.335, +0.313) and the three D-claimed to their side by ~0.40 (−0.480, −0.300, −0.407),
and **all five land on their claimed side** — 5/5. Per cell it is not noiseless (one D-cell for
`100133`, two B-cells for `42274`, one for `94735`), which is why the mean and the cell counts are
both shown rather than a vote. Second, **`105297` sits on the D side — with the smallest gap in the
cluster** (0.110 against 0.300–0.480 for every claimed member). It is the least committed neuron of
the six, and its leaning is D.

## Instrument 3: the FAFB-facing line the annotation rests on

Re-read from the tracked run rather than from the curated string, and the cited numbers are exact:
best `rank_union` partner `s-CPDN3B` **−0.1839** (`SMP.2022`, jaccard 0.2500, cosine 0.5692, pool
n=6) > `s-CPDN3D` **−0.3406** (`SMP.2160`, n=12) > `s-CPDN3C` **−0.3868** (`SMP.2190`, n=15).

Stronger for B than my first pass conceded: B also wins on **top-3 mean** (−0.2587 vs D −0.3830) and
on **mean** (−0.3959 vs −0.5419), and B has the *smallest* partner pool, so the bias a max statistic
borrows from larger pools runs against B and B wins anyway.

But scored against the adopted claims inside this same cluster, that instrument is not clean
(`smp227_fafb_homologs.csv`):

| bodyId | claimed | by_max | correct | by_top3mean | correct | by_mean | correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 100133 | B | B | ✓ | B | ✓ | B | ✓ |
| 84060 | B | B | ✓ | B | ✓ | B | ✓ |
| 124307 | D | D | ✓ | D | ✓ | **B** | ✗ |
| 42274 | D | **B** | ✗ | D | ✓ | **B** | ✗ |
| 94735 | D | D | ✓ | D | ✓ | D | ✓ |
| 105297 | — | B | | B | | B | |

4/5 by the max the annotation quotes, 5/5 by top-3 mean, 3/5 by mean — and **every failure is a
D-claimed neuron pulled to B**, which is exactly the direction of the disagreement about `105297`.
`42274` is the known case: its best FAFB partner is a B neuron (−0.0222 vs −0.0712), yet the cluster's
own substructure puts it firmly D-side (0.4842 vs 0.1846, 13 of 15 cells). Trusting the FAFB-facing
max there would mean re-annotating a *claimed* neuron against both other instruments.

## Is `SMP227` one unit?

Its own 15 pairs' mean similarity beats every reference group's internal pair mean in **10 of 15
cells** (cosine/downstream 0.7282 vs 0.3647 / 0.2881 / 0.2861); the 5 exceptions are all `upstream`.
So the name does mark a tight cluster — tighter than the FAFB type pools that claim it — and inside it
there is a real B-side and D-side, which is what makes the split worth adjudicating at all.

## Reading, and the decision it leaves

Three instruments, two answers: intra-male-CNS profiling says **D** (both views, logBF 32.9/21.7, and
it recovers 5/5 known cases); the cluster's own substructure says **D** (11 of 15 cells, smallest gap
of the six, and it reproduces the mapper's partition with no FAFB input); the FAFB-facing homolog
ranking says **B** (on all three summaries, against its pool-size bias — but it is the instrument that
misplaces the known D neuron `42274` in the same direction).

**Recommendation: `s-CPDN3D`.** The two lines that agree on D are also the two that are correct on
every *known* case in this cluster (5/5 and 5/5), while the line that says B is wrong on one of them.
`105297`'s FAFB-facing best partner being `SMP.2022` is a real signal and should stay cited, but it is
a signal this run has shown it cannot read reliably at this boundary.

Not applied — this is a curation call, and it moves no count either way: `105297` is pooled, not
claimed, so B stays 204, the claim sets and the four deck pages are untouched, and only
`custom_annotation` in `data/clock_native_and_mapper/MCNS_native_and_mapper.csv` changes (regenerated
by `16` from the curated file).

## Corrections made while re-inspecting

- `ARTIFACT_INDEX.md` §2.8 said `SMP227`'s six "go three ways (`s-CPDN3D` 3 / `s-CPDN3B` 2 /
  `s-CPDN3C` 1)". **`s-CPDN3C` claims 0 of them** — the "1" double-counted `105297`, whose
  `fafb_mapped_type` lists all three pools. Fixed to two claimed sides plus one unclaimed neuron.
- This record's first draft quoted `rank_corr`/`rank_corr_union` votes as "8/9 and 7/9", which counted
  the duplicated `type_avg` view. Over the two real views it is **5/6 and 5/6**. Corrected above.
- The first draft also called the FAFB-facing line "a counter-reading, not a refutation" without
  measuring it. Measured now: it prefers B on three summaries, and it is 4/5, 5/5 and 3/5 against the
  adopted claims depending on which is used. Instrument 3 replaces that paragraph.
- `RESOLUTION_FLOOR` was tried first as a gate (drop cells resolving below half) and **removed**: every
  cell cleared 0.73, so a gate that never bites is not a guard.

## Provenance

DROCAT `4ec8480` on `v4.5.0`, `drocat_dirty: true` — measured rather than assumed: `git status
--porcelain -uno` is **empty**, i.e. every tracked file matches HEAD, and the flag is set only by two
untracked directories (`build/`, `dist/`); none of the 26 modules this run loaded from inside DROCAT
resolves under either. The code that produced these numbers is committed, which is what §5's caveat is
about — but §5 grades the flag, not the diff, so this record stays **working, not quotable** until the
run is repeated from a tree without those two directories.

## Next

Decide `105297` (recommend D, above); if flipped, update
`user_data/mcns_mapped_type_annotations.csv` with this record cited as the evidence and re-run `16`.
Supersede the two attempts that led here (`smp227_1` without controls, `smp227_2` scored by raw vote
count) into `archive/2026-10-02_pre-smp227_3/`, which is already done on disk.

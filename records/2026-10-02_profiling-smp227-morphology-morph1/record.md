# smp227 morphology: does the arbor say what the connectome said?

**Date** 2026-10-02 · **Script** `analysis/18_smp227_morphology_check.py --stamp morph1 --frames A,B
--methods vector_v2,nblast`
**Backend** DROCAT `src/morphology_comparison.py:187 MorphologyProfileComparer` (frame A) and the
cross-dataset path `src/comparison/morph_cross_dataset.py` — `fetch_source_skeletons:387` →
`transform_queries:450` → `score_pairs:505` → `null_baselines:727` (frame B)
**Datasets** `male-cns:v1.0`, `flywire_FAFB_v783` · **Provenance** `drocat_dirty: false` at `0f57036`

## Question

`17` answered this for the connectome. The same six male-CNS `SMP227` neurons are now read by
**morphometry**, in the two frames the question has: against their own volume (which is what the
mapper's claim blocks live in) and against FAFB (which is what the annotation is a label for).
Average bodyId-pair morphology similarity, per reference group, with the same rule as `17`: an
instrument earns a reading only to the extent it recovers a placement that is already known.

## Method

| | |
| --- | --- |
| subjects | 64 male-CNS neurons: 6 probes, 15 controls (5 lent by each reference group), 43 reference members |
| reference groups | the mapper's claimed members with every SMP227 neuron held out: B 15 · C 11 · D 17 |
| frame A | `MorphologyProfileComparer(aggregation_level='bodyid')`, once per method → 64×64 `bodyid_similarity_{vector_v2,nblast}.csv`; local skeletons only, no online fetch |
| frame B | 21 queries (probes + controls) transformed into FAFB's render space, **1974 pairs** against the **94** FAFB neurons of the three types (25 B / 32 C / 37 D), each query also given a seeded **null baseline of 200** neurons |
| run folders | `data/raw/morphology/{mcns-vector_v2-morph1, mcns-nblast-morph1, mcns-to-fafb-vector_v2-morph1.csv}` (5.0 MB + 5.0 MB + 124 KB, ignored) |

Frame B is scored in the **target's** space and cross-dataset scores are not comparable between
queries in absolute terms, so it also reports the share of a query's pairs that clear its own null
p95 — DROCAT's own device for that. DROCAT never runs NBLAST across datasets, so frame B is
`vector_v2` only.

## Calibration first: two of the three morphometers do not work here

Share of the 15 held-out controls whose best-matching group is the type the mapper claims for them:

| instrument | B controls | C controls | D controls | total | verdict on the instrument |
| --- | --- | --- | --- | --- | --- |
| `MCNS morph_vector_v2` | **5/5** | **5/5** | **1/5** | 11/15 | usable for B and C; **cannot see D** — its 4 misses all go to B or C |
| `MCNS morph_nblast` | 2/5 | 5/5 | **0/5** | 7/15 | **excluded**: every D control lands on C, a pure attractor |
| `MCNS->FAFB morph_v2` | 3/5 | 2/5 | 3/5 | 8/15 | **excluded as weak**: 0.53 against a 1/3 chance floor for three classes |

NBLAST's failure is not marginal, it is self-contradictory: it scores the two B-side siblings
`100133`–`84060` at **0.0014** apart where vector_v2 says **0.5943**, and it puts `94735` on the
opposite side of the cluster from every other instrument. It is kept in the tables as a measured
non-instrument on male-CNS skeletons, not as a reading.

## What the usable morphology says

**Frame A, against the claimed pools** (`morph_verdict.csv`; scores are mean pair similarity):

| bodyId | claimed | vector_v2 call | B / C / D | margin |
| --- | --- | --- | --- | --- |
| 100133 | B | **B** ✓ | 0.6126 / 0.0485 / 0.3993 | 0.213 |
| 84060 | B | **B** ✓ | 0.5005 / 0.0796 / 0.3742 | 0.126 |
| 124307 | D | B ✗ | 0.4369 / 0.3200 / 0.3359 | 0.101 |
| 42274 | D | C ✗ | 0.3150 / 0.4288 / 0.2931 | 0.114 |
| 94735 | D | C ✗ | 0.2100 / 0.2118 / 0.1605 | 0.002 |
| **105297** | — | **B** | 0.4393 / 0.1677 / 0.3200 | 0.119 |

Two of five claimed placements recovered — exactly the D-blindness the calibration predicted, so the
three ✗ rows are the instrument's known failure and not evidence about those neurons. The B call for
`105297` is the one row of this table that its own calibration does *not* disqualify: B is what this
morphometer answers correctly 5/5 times.

**Frame A, inside the cluster** (`morph_siblings.csv` — no claim block, no FAFB, just the six arbors
against each other, split by the side the mapper put each on). This is the frame where morphology is
fully calibrated: it recovers **5/5** known placements.

| bodyId | claimed | vs B-side | vs D-side | side | gap |
| --- | --- | --- | --- | --- | --- |
| 100133 | B | 0.5943 | 0.4767 | B ✓ | 0.118 |
| 84060 | B | 0.5943 | 0.4022 | B ✓ | 0.192 |
| 124307 | D | 0.5088 | 0.7223 | D ✓ | 0.214 |
| 42274 | D | 0.3710 | 0.7355 | D ✓ | 0.365 |
| 94735 | D | 0.4384 | 0.6361 | D ✓ | 0.198 |
| **105297** | — | **0.6540** | 0.6012 | **B** | **0.053** |

So the arbor says **B** — and again with the smallest gap in the cluster, 0.053 against 0.118–0.365
for every known case. `105297` is the neuron that is least committed to either side in *both*
phenotypes: connectivity gave it D at gap 0.110 (smallest there too), morphology gives it B at 0.053.

**Frame B** says D (`0.3521` B / `0.3278` C / `0.4237` D, and 0.676 of its FAFB-D pairs clear its own
null p95 against 0.480 for B) — but at 8/15 control recovery that is 0.53 against a 1/3 chance floor,
and it disagrees with the mapper's own claims on three of five known probes (`100133`→D, `124307`→B,
`42274`→B). It is reported and not used.

## Where this leaves the decision from `17`

`17` recommended flipping `105297` to `s-CPDN3D`. **Morphology argues against that flip, and I am
withdrawing the recommendation.** The full board, with each instrument's own accuracy:

| instrument | call for 105297 | accuracy on known cases |
| --- | --- | --- |
| connectivity, calibrated against claim blocks (`17`) | D | 5/5 probes, 13–15/15 controls per class |
| connectivity, inside the cluster (`17`) | D (gap 0.110) | 5/5 |
| morphology, against claim blocks (this run) | B | 11/15, D-blind |
| morphology, inside the cluster (this run) | **B (gap 0.053)** | **5/5** |
| morphology, cross-dataset (this run) | D | 8/15 — excluded |
| morphology, NBLAST (this run) | C | 7/15, D 0/5 — excluded |
| FAFB-facing homolog ranking (`17`, re-read) | B on all 3 summaries | 4/5 by max, 5/5 by top-3 mean |

Two usable instruments say D and two say B, and the two that say B are the two whose subject is the
**arbor** — which is what a FAFB `type` name is a label for. The tiebreak is not the vote count, it is
that the annotation names a FAFB type and the FAFB-facing evidence (the homolog ranking) and the
anatomical evidence agree on B, while the D readings come from resemblance to male-CNS peers, i.e.
from the mapper's own neighbourhood — which propagates its partition rather than testing it.

**Recommendation, revised: keep `s-CPDN3B`, and put the conflict in the note beside it.** The
curated row currently cites only the homolog ranking; it should say that connectivity — the
best-calibrated single instrument — reads D, and that `105297` is the one neuron of the six whose
connectome and arbor point to different sub-blocks. Not applied: `user_data/` is read-only to
analysis scripts and the label is a curation call. Blank `custom_annotation` (as on 26 of the 33
ambiguous neurons) is the other honest option and would erase the FAFB-facing reading, so I would not.

Nothing moves either way: `105297` is pooled, not claimed, so B stays 204 and no deck count changes.

## Provenance

`provenance.json`: DROCAT `0f57036` on `v4.5.0`, **`drocat_dirty: false`** — the first run in this
thread whose tree is clean, so §5 grades it quotable. `17`'s connectivity run was recorded at
`4ec8480` **dirty** (two untracked directories), so the two halves of the same argument did not start
on the same footing; `17` is being re-run on this clean head as `smp227_4` and its calls must be
confirmed identical before its numbers are quoted beside this record.

## Next

Confirm `smp227_4` reproduces `smp227_3`'s six calls, then either re-issue the annotation note with
the conflict stated, or blank it. Superseded in passing: the partial `morph2` (NBLAST alone) and
`morph1`'s first two passes, which predate the role fix — without it the 43 reference members were
scored as if they were controls, which is what turned the first calibration line into a meaningless
11/58.

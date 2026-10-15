# 55 — the NBLAST intra pass: the second morphology method the Comparison panel offers

**Date**: 2026-10-13 14:48 → 15:10 · **Script**: `analysis/55_morphology_clock_comparison.py --stamp nblast685 --phase intra --method nblast` ·
**DROCAT**: head `78ffc8e7969cf64876a323bc9d9e0c7aee48b1b3` on `v4.5.0`, **`drocat_dirty: false`** ·
**Grade**: **quotable**.

## Why this pass exists

The 2026-10-13 brief was that the statistics must "cover all metrics". `54`'s connectivity
backend publishes five metrics × three directions and `58` tests all fifteen per volume, but the
morphology half had only ever been driven with `vector_v2`: `55`'s own docstring said "NBLAST is
intra-only and is not run", which was a decision, not a limitation — `MorphologyProfileComparer`
accepts `method="nblast"` (`morphology_comparison.py:280`) and the UI's Morphology > Comparison
panel offers it. An ungenerated method is an untested metric, so the folder could not claim
complete coverage.

## Script change

`55` gained `--method {vector_v2,nblast,both}` for the intra phase (the cross backend scores
vectors only — `morphology_comparison.py:17-22` states NBLAST is intra-dataset — so
`--phase cross` refuses a non-default method rather than silently ignoring it). `METHOD` stayed the
cross-run constant; `gate_intra()` and `run_intra()` take the method, and the manifest now records
`methods_intra` beside `method_cross`. A new `newest_method()` resolves a volume's folder **per
method**, because the two methods write separate folders under one name prefix — the discovery a
consumer must do, and the trap `58` now implements.

## Cost, measured before committing to it

A 16-neuron probe on male-CNS dotprops: **4.43 ms per pair** (both orientations, which is how
`_nblast_matrix` scores), so 29,890 + 29,161 + 19,503 pairs ≈ **5.8 minutes of scoring** for the
whole 685-neuron population. Actual wall time was 22 minutes, the difference being dotprops:
`cache/flywire_FAFB_v783/skeletons/` holds 54 files against male-CNS's 4,120 and BANC's 5,942, so
FAFB's 242 skeletons had to be resolved. The backend's own cost warning
(`NBLAST_WARN_NEURONS = 30`) fires at these sizes by design and lands in each folder's
`user_warning_notes.txt`.

## Deliverables — all gates green

`morphology_comparison_MCNS_…_20261013_144959/`, `…_FAFB_…_150531/`, `…_BANC_…_151021/`, each with
`group_level/group_similarity_nblast.csv` (21 × 21), `bodyid_level/bodyid_similarity_nblast.csv`
(245 / 242 / 198², every member `compared` — the gate that refuses a `no vector` member, because a
NaN cell would understate the matrix), label-axed axes, `members.csv`, `report.html`.
Core force-added per §3 (6 files each); nothing here supersedes the morning's `vector_v2` folders,
which stay live beside them as a different method.

## What NBLAST says — the finding `58` quantifies

The NBLAST matrices are symmetric with diagonal 1.0, but their **levels are far lower and often
negative** (male-CNS within-type means ≈ +0.2 to +0.7; FAFB and BANC mostly negative, down to
−0.66). Under the same label-permutation test as every other cell, NBLAST separates the settled
clock types much worse than `vector_v2`:

| volume | cohesive types, `vector_v2` | cohesive types, `nblast` |
| --- | --- | --- |
| male-CNS | 20 / 21 | **5 / 21** |
| FAFB | 12 / 21 | **5 / 21** |
| BANC | 21 / 21 | **6 / 21** |

So "intra-type similarity is not significantly higher than inter-type" is, in the NBLAST space, the
normal outcome rather than the exception — and it is a statement about the **method**, not about
the labels: the same neurons, the same labels and the same test pass on `vector_v2` and fail on
NBLAST. `records/2026-10-13_type_mapper-intra-vs-inter-similarity-settled685/` carries the census
and `data/profiling_and_comparison/similarity_statistics/figures/` draws it (the `NB·I` column of each
per-dataset panel is where the story is).

## Decisions

- The article's morphology reading stays on `vector_v2` — it is the only method defined
  cross-dataset, so it is the one the cross-dataset figures and the map-back readings share a space
  with. NBLAST is added as a **coverage** result and a caution: a shape claim that survives
  `vector_v2` but not NBLAST is method-dependent, and `58` now says which types those are.
- No `54` change; no DROCAT change (§1).

# 2026-10-26 — SMP227/CB4091 B/C/D loop-and-tail review (withdrawn)

> **WITHDRAWN after the FAFB C/D reference review (`124`).** FAFB C/D morphology does not recover the paper labels (vector-v2 spectral ARI .456; shape clustering ≈0), so the cell-level C16/D4 call is not defensible. The final MCNS grouping remains the pre-correction scheme (SMP227 B3/D3, CB4091 C14/D6; .3776, 22/23).


## Question

The paper’s s-CPDN3A–E are morphology classes. Re-inspect B/C/D with its three shape rules — B:
no closed loop, two separated projection areas; C: closed loop; D: closed loop plus a
dorsal–ventral tail — and review the MCNS grouping, especially the previous whole-type
correction SMP227→D / CB4091→C.

## Evidence

The paper’s Fig. 2F (s-CPDN3B) shows two separated projection fields, Fig. 2G (s-CPDN3C) a closed
loop, and Fig. 2H (s-CPDN3D) a loop with a dorsal–ventral tail. Front (x–z) and side (y–z) views
of the MCNS skeletons reproduce these forms:

| native type | call | cells | morphology |
|---|---|---|---|
| SMP227 | **B** | 100133, 84060, 105297 | two separated projection areas; no closed loop |
| SMP227 | **D** | 124307, 42274, 94735 | closed loop + dorsal–ventral tail |
| CB4091 | **C** | 18681, 36307, 41310, 47043, 551584, 55950, 56763, 69368, 71417, 79028, 81097, 82806, 99620, 67273, 78467, 80517 | closed loop; no dorsal–ventral tail |
| CB4091 | **D** | 580843, 58554, 80536, 68760 | closed loop + dorsal–ventral tail |

This **rejects the previous whole-type group correction** (all SMP227 D, all CB4091 C): it erased
the B-like SMP227 cells and the D-like CB4091 cells. Vector-v2 alone also overcalled three linear
CB4091 cells (67273, 78467, 80517) as D; their side views show no loop or dorsal–ventral tail, so
they are C. `68760` is the opposite case: connectivity placed it C, but its loop+tail morphology is
D. The three front/side galleries are the review evidence.

## Corrected MCNS regrouping

Corrected broad counts: **A 37 / B 23 / C 38 / D 37 / E 24**. The same 15% within-broad Jaccard
tail, min-4, 3–5-per-broad and 95%-floor-coverage rules were rerun.

| state | k | A/B/C/D/E | size-weighted J | floor | min group | native ARI | native purity | removed |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| pre-correction | 23 | 5/4/4/5/5 | .3776 | 22/23 | .2245 | .605 | .859 | 24 |
| group-only correction (rejected) | 24 | 5/4/5/5/5 | .3822 | 24/24 | .2813 | .605 | .904 | 24 |
| **loop/tail correction** | 23 | 5/4/4/5/5 | **.3772** | **22/23** | .2245 | **.611** | .866 | 25 |

The loop/tail scheme is slightly below the rejected group-only scheme on the mean but preserves
the B and D morphologies and has a higher native ARI. One subtype remains below the MCNS floor:
B4 (SMP226/CB3252, .224), not a reviewed SMP227/CB4091 group. Ten spectral seeds reproduce the
labels with ARI 1.000 in every broad.

Retained reviewed cells:

- **B3** — two B-like SMP227 (84060, 100133) with CB3252. `105297` is B-like but is the lowest
  within-B Jaccard cell and is dropped by the B connectivity tail.
- **C4** — pure CB4091, n=10. The C tail drops 78467, 67273, 81097, 80517, 99620 and 551584.
- **D1** — three D-like SMP227 plus CB4091 `80536`; **D2** — CB4091 `58554` with other D types.
  The D tail drops the D-like CB4091 `580843` and `68760`.

The corrected combined final is MCNS **.3772, 22/23**; FAFB **.3746, 23/23**; BANC **.1980,
16/19**. FAFB/BANC are unchanged.

## Outputs

`data/profiling_and_comparison/figures/s_cpdn3_regrouping_final/morphology_correction_loop_tail/`:

- `smp227_cb4091_loop_tail_review.csv` — per-cell current, group-only, loop/tail call, evidence,
  group, vector-v2 means, tail and corrected subtype.
- `corrected_mcns_members.csv`, `corrected_mcns_groups.csv`, `corrected_mcns_overall.csv`,
  `corrected_mcns_tail.csv`.
- `corrected_final_members.csv`, `corrected_final_groups.csv`, `corrected_final_overall.csv` —
  loop/tail MCNS + unchanged FAFB/BANC.
- `old_vs_loop_tail_mcns.csv` — pre, rejected group-only, loop/tail.
- `smp227_front_side.png`, `cb4091_C_front_side.png`, `cb4091_D_front_side.png`.
- `README.md`.

The earlier `morphology_correction/` folder is retained as the rejected group-only pass and is
marked superseded in its README/record and in the final folder.

## Gates — all green

- All 26 reviewed cells have a loop/tail call; SMP227 B3/D3 and CB4091 C16/D4.
- Corrected MCNS counts A37/B23/C38/D37/E24; every subtype ≥4 neurons; 3–5 per broad.
- Corrected MCNS has 22/23 subtypes above floor; ten seeds ARI 1.000.
- Corrected final retains 134 MCNS + 132 FAFB + 97 BANC = 363 neurons; corrected MCNS retained +
  removed = 159.
- All three front/side galleries are above 50 KB.

## Caveats

- The call is a visual morphology review; source tables are not edited.
- The group/exemplar field is reported but is not the decision rule where it conflicts with arbor
  shape.
- `105297` (B-like) and `580843`/`68760` (D-like) are dropped by the connectivity tails, not by
  morphology.
- Dataset-local subtypes; no cross-dataset homology of MCNS A1/B1/etc.

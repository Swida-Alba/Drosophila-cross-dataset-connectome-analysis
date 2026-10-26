# 2026-10-26 — SMP227 and CB4091 morphology-only correction (superseded)

> **WITHDRAWN (2026-10-26):** the whole-type group correction SMP227→D / CB4091→C was rejected, and the later C16/D4 loop/tail call was withdrawn after the FAFB C/D reference review (`records/2026-10-26_type_mapper-fafb-cd-morphology-review/`). The final MCNS grouping remains the pre-correction scheme.

## Question

The final MCNS regrouping assigned SMP227 across s-CPDN3B/D and CB4091 across s-CPDN3C/D from
connectivity. The Zandawala et al. 2024 s-CPDN3A–E are morphology classes. Should the two native
types be reassigned as whole morphology units, and how does the corrected MCNS regrouping compare?

## Original morphology groups

The male-CNS table's `group` field and the curated exemplar settlement in
`MCNS_validated_245.csv` resolve both native types:

| native type | n | original MCNS group(s) | exemplar curated | old broad | corrected broad |
|---|---:|---|---|---|---|
| SMP227 | 6 | 42274 (all six) | 42274 → s-CPDN3D | B 3 / D 3 | **D (all)** |
| CB4091 | 20 | 36307 (8), 41310 (5), ungrouped 7 | 36307/41310 → s-CPDN3C | C 14 / D 6 | **C (all)** |

The current B/D and C/D splits are therefore **not** the original morphology groups. The seven
ungrouped CB4091 neurons are assigned C by the native type and flagged in the review table.

## Why vector-v2 alone was not enough

MCNS intra-dataset vector_v2:

- SMP227 mean to B .472 / C .407 / D .447; within-type .585. The compact B-like cells
  (100133, 84060, 105297) and elongated D-like cells (124307, 42274, 94735) are distinct
  variants, but all belong to group 42274.
- CB4091 mean to B .355 / C .309 / D .376; within-type .433. The dense C-like and sparse
  D-like arbors are distinct variants, but the original groups are C.

The skeleton review galleries (`smp227_morphology.png`, `cb4091_morphology.png`) show these
within-type variants. A vector-v2-driven assignment would preserve both connectivity splits;
the original morphology group/exemplar says both are single morphology classes. I therefore use
the original group assignment, not the vector-v2 argmax.

## Corrected MCNS regrouping

The corrected MCNS broad counts are **A 37 / B 20 / C 42 / D 36 / E 24** (nine neurons moved:
3 SMP227 B→D, 6 CB4091 D→C). The same 15% within-broad Jaccard tail, minimum four neurons per
subtype, 3–5 subtypes per broad, and 95%-floor-coverage selection were rerun.

| state | k | A/B/C/D/E | size-weighted J | floor | min group | native ARI | native purity |
|---|---:|---|---:|---:|---:|---:|---:|
| pre-correction | 23 | 5/4/4/5/5 | .3776 | 22/23 | .2245 | .605 | .859 |
| **morphology-corrected** | 24 | 5/4/5/5/5 | **.3822** | **24/24** | .2813 | .605 | **.904** |

The corrected scheme is better on every acceptance measure, and all 24 subtypes are above the
MCNS DN2 floor. The corrected members are:

- **D4** — the six SMP227 neurons, pure SMP227, n=6, mean .347, above floor.
- **C3 / C4** — 14 CB4091 neurons, pure CB4091, n=5+9, means .378/.345, both above floor.
- The corrected C tail removes six CB4091 neurons: 78467, 67273, 81097, 580843, 80517, 99620
  (within-C Jaccard .109–.131). Four were former D assignments and two former C. The two former
  D-assigned CB4091 with adequate C similarity (58554, 80536) remain C.

Ten spectral seeds reproduce the corrected labels with ARI 1.000 in every broad.

## Effect on the final scheme

FAFB and BANC are unchanged. The corrected combined final is:

| dataset | removed/retained | k | A/B/C/D/E | size-weighted J | floor | native ARI | native purity |
|---|---:|---:|---|---:|---:|---:|---:|
| MCNS | 24/135 | 24 | 5/4/5/5/5 | **.3822** | 24/24 | .605 | .904 |
| FAFB | 25/132 | 23 | 5/4/5/5/4 | .3746 | 23/23 | .538 | .811 |
| BANC | 17/97 | 19 | 5/3/3/5/3 | .1980 | 16/19 | .226 | .680 |

The pre-correction MCNS row (.3776, 22/23) is superseded. The final output folder's main
`regrouping_*` tables remain the pre-correction generation; `morphology_correction/` inside it
holds the corrected MCNS and corrected combined tables.

## Outputs

`data/profiling_and_comparison/figures/s_cpdn3_regrouping_final/morphology_correction/`:

- `smp227_cb4091_review.csv` — per-neuron current/corrected broad, original group, exemplar
  settlement, vector-v2 means, visual variant, corrected tail and subtype.
- `corrected_mcns_members.csv`, `corrected_mcns_groups.csv`, `corrected_mcns_overall.csv`,
  `corrected_mcns_tail.csv` — the corrected MCNS scheme.
- `corrected_final_members.csv`, `corrected_final_groups.csv`, `corrected_final_overall.csv` —
  corrected MCNS + unchanged FAFB/BANC.
- `old_vs_corrected_mcns.csv` — old/new metrics.
- `smp227_morphology.png`, `cb4091_morphology.png` — the reviewed arbors.
- `README.md` — the report.

## Gates — all green

- SMP227 all corrected to D; CB4091 all corrected to C.
- Corrected MCNS counts A37/B20/C42/D36/E24.
- Every corrected MCNS subtype has at least four neurons; 3–5 per broad; all 24 above floor.
- Ten spectral seeds ARI ≥0.99 (measured 1.000).
- Corrected final retained table has 364 neurons; corrected MCNS retained + removed = 159.
- Both morphology galleries are above 50 KB.

## Caveats

- The correction is an overlay; `MCNS_validated_245.csv` is not edited. The original group field
  and exemplar settlement are the morphology basis, not a re-annotation of the source table.
- Seven ungrouped CB4091 neurons have no original group; they take C from the native type.
- SMP227's B-like cells are retained as D within-group variants; the correction does not claim
  the six arbors are identical.
- FAFB/BANC and the dataset-local nature of the subtype labels are unchanged.

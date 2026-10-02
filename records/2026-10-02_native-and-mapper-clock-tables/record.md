# Native + mapper status, one row per neuron, per target volume

**Date** 2026-10-02 · **Script** `analysis/16_native_and_mapper_tables.py --stamp natmap1`
**Datasets** source `flywire_FAFB_v783`; targets `banc_v888`, `male-cns:v1.0` · mode `exact`

## Question

Per volume: which neurons are clock neurons by the volume's own annotation, which does the FAFB
mapping reach, and how far does it reach — one row per neuron, so `is_native` and `mapper_status`
can be cross-tabulated instead of reconciled by hand across two tables.

## Output

| file | rows | columns |
| --- | --- | --- |
| `data/clock_native_and_mapper/BANC_native_and_mapper.csv` | **213** | `bodyId, type, instance, Class, Sub Class, is_native, mapper_status, fafb_mapped_type, custom_annotation` |
| `data/clock_native_and_mapper/MCNS_native_and_mapper.csv` | **219** | `bodyId, type, instance, fafb_clock_type, is_native, mapper_status, fafb_mapped_type, custom_annotation` |

Every row carries the volume's own annotation columns, then `is_native`, `mapper_status`, and
`fafb_mapped_type` — the FAFB clock type(s) whose flow claimed or reached this neuron.

**2026-10-02, second pass:** the native columns are no longer blank on mapped-only rows. A neuron
the mapping brings in still *has* a male-CNS `type` and `instance`, and hiding that behind `is_native`
threw the information away, so `16` now fills `type`/`instance` (and BANC's `Class`/`Sub Class`) from
the volume's own index for every row — all **167** mapped-only male-CNS rows carry their own name,
and `rows_without_own_type` is 0 in both volumes. `is_native` remains the flag that says whether the
volume's annotation makes it a clock neuron. `fafb_clock_type` stays `14`'s native-only column, so it
is blank on mapped-only rows by design.

Rows are **sorted by `fafb_mapped_type`**, unreached neurons last (an empty string would otherwise
sort to the top), then by `bodyId`.

Two guards back this. A native row's own annotation must equal the volume's index for the shared
columns — `14` read that index, so a disagreement means one side moved — and it caught a real
artifact on first run: BANC's `Class` is NaN in the parquet and `""` in the CSV, which looked like
51 conflicts until normalised, and 51 is exactly the count of BANC's unannotated rows. Second, no
row may come out without its own `type`.

## The four labels, and what each is keyed on

| `mapper_status` | definition | BANC | male-CNS |
| --- | --- | --- | --- |
| `claimed` | in an **adopted flow's** pool — `03`'s claim set, the only basis §9 allows behind "the mapping maps something" | **198** | **204** |
| `pooled` | not claimed, but inside the pool of a pair the decision *did* adopt | 2 | 15 |
| `evidence_reached` | not claimed, and reached only through pairs the decision never adopted (disclosure) | 7 | 0 |
| `not_mapped` | native clock neuron that no clock flow's pool mentions at all | 6 | 0 |

The three mapper tiers sum to **207** (BANC) and **219** (male-CNS) — exactly §9's published pool
union for each volume — and are disjoint by construction.

## Verification of the classification

The tiers are not asserted, they are checked against three numbers the repo already published:

1. **`03`'s claim sets**, neuron for neuron: the `claimed` rows equal the manifest's
   `FAFB-to-{BANC,MCNS}` ids (198 / 204). `15` already refuses to write otherwise, and `16` reads
   only `15`'s `claimed_body_ids`, so adoption is never re-derived here.
2. **`10`'s published nine** (`data/raw/type_mapping/banc_only_clock_neurons.csv`): BANC's
   `pooled` + `evidence_reached` = 9 must be that exact bodyId set. It is, and the split reproduces
   the causes `10` recorded — **7 on unadopted flows** (LMTe01 4, LTe71 1, CB3767 2) and **2 inside
   an adopted flow whose pool excludes their bodyId** (`CB3508`, `l-LNv`).
3. **`08`'s (A ∪ C) − B = 15**: BANC's native-but-not-claimed rows (`pooled` 2 + `evidence_reached`
   7 + `not_mapped` 6) must be that population. They match **neuron for neuron**, not just in
   count, and the type breakdown is SMP217 6 · LMTe01 4 · CB3767 2 · LTe71 1 · l-LNv 1 · CB3508 1.

The script stops if any of the three drifts.

**What the tiers are deliberately NOT keyed on:** the export's `mapping_status`. It is a derivation
label, not a verdict — `flow_is_claimed` (`src/comparison/mapping_visualization.py:73`) asks only
whether the target is in `mapping_target_types` — and 139 of BANC's 198 claimed neurons sit on rows
it labels `valid_split_evidence`. Had the tiers been built on that label, `pooled` would have been
read as "adopted" and the classification would have been wrong for two-thirds of the set.

## What the table makes visible

- **BANC is closed**: all 213 native neurons appear, 207 of them reached by the mapping in some
  form, and **no neuron is mapped into BANC that BANC does not itself call clock** (`mapped_only`
  = 0). The six `not_mapped` are all `SMP217`, `Sub Class == 'DN3'`, `Class` empty — the set the
  FAFB→BANC route never reaches and the FAFB→male-CNS→BANC route exists to describe (`12`).
- **male-CNS is the mirror image**: 52 native, all 52 claimed (`M ⊆ B`, `13`'s finding), and **167
  neurons the mapper brings in that male-CNS does not call clock at all** — 152 of the 204 claims
  are beyond the conventional nuclei.
- The `both` column in the manifest is native ∧ reached by *any* flow: **207** for BANC (213 native
  minus the 6 SMP217) and **52** for male-CNS (all of them, since M ⊆ B). Native ∧ claimed alone
  would be 198 and 52.

## Status

DROCAT `743746d` at write time. Reads only: `14`'s and `15`'s committed tables plus `10`'s and
`08`'s published artefacts, so no render grade is involved.

## Next

`fafb_mapped_type` is `;`-joined where several FAFB clock types reach one neuron — but measured,
**no cell in either volume is multi-valued**, because `03`'s curated override already resolved the
male-CNS double claims to one type each. So the join is a container for a case the curation has
since closed.

## `custom_annotation` — where the mapper did not resolve the FAFB type

**2026-10-02, third pass.** A single `fafb_mapped_type` is not always a mapper *resolution*. Counting
how many FAFB clock types' pools mention each neuron, the mapper leaves **10 male-CNS neurons** and
**23 BANC neurons** ambiguous — reached by more than one FAFB clock type — and the table's `custom_annotation`
column now carries the FAFB type a person assigned where one exists.

| volume | ambiguous neurons | the disagreement | annotated | unannotated |
| --- | --- | --- | --- | --- |
| male-CNS | **10** | `5thsLNv_LNd6` × 4 reached by `5th-LNv` *and* `LNd_CRY+_ITP+`; `SMP227` × 6 reached by `s-CPDN3B`/`C`/`D` | 7, from `user_data/mcns_double_claimed_assignments.csv` | 3: `100133`, `84060` (both carried as `s-CPDN3B`), `105297` (`s-CPDN3C`, pooled) |
| BANC | **23** | all `s-CPDN3A` vs `s-CPDN3D` | 0 — **no curation file exists for BANC's mapping ambiguity** | all 23 |

So for those 10+23 neurons `fafb_mapped_type` is either a human assignment (the 7) or the mapper's
own single pick among several that reached the neuron (the 3 + BANC's 23). The column makes that
difference readable per row instead of buried in `03`.

**This corrects what I wrote about the same table an hour earlier** — "no cell is multi-valued,
because `03`'s curated override already resolved the male-CNS double claims". The first half was
true and the reasoning was wrong: nothing is multi-valued because the pipeline *collapses* the
ambiguity to one type, and for 26 of the 33 ambiguous neurons that collapse is not backed by a
recorded decision.

Two gates on the column: a `custom_annotation` must be one of the FAFB types whose pool actually
reached that neuron (it cannot invent a mapping), and where present it must equal
`fafb_mapped_type` — `03` applied the assignment, so a divergence would mean the table and the
claim set disagree. Both hold on all 7 rows.

For male-CNS the two FAFB-name columns now agree on all 52 native rows (`fafb_clock_type` ==
`fafb_mapped_type` on 52/52), so `fafb_clock_type` is redundant wherever it is filled. It is kept
because it is `14`'s column and the native table's separated-names promise, but if the article
reads only one of them, it should be `fafb_mapped_type`, which is defined for every mapped row.

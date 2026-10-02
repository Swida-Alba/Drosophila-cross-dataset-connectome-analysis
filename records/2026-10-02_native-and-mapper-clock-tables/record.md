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
| `data/clock_native_and_mapper/BANC_native_and_mapper.csv` | **213** | `bodyId, type, instance, Class, Sub Class, is_native, mapper_status, fafb_mapped_type` |
| `data/clock_native_and_mapper/MCNS_native_and_mapper.csv` | **219** | `bodyId, type, instance, fafb_clock_type, is_native, mapper_status, fafb_mapped_type` |

Every row carries the native table's own columns (`14`), then `is_native`, `mapper_status`, and
`fafb_mapped_type` — the FAFB clock type(s) whose flow claimed or reached this neuron. A neuron
that is mapped but not native has blank native cells by construction, which is why male-CNS's 219
rows include 167 with an empty `type`.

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

`fafb_mapped_type` is `;`-joined where several FAFB clock types reach one neuron — the male-CNS
double-claim cases `03` curated. If the article needs one type per neuron, that is a curation
decision, not a filter, and belongs in `user_data/`.

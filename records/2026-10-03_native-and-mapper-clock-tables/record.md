# `16` on the 2026-10-03 pin — per-neuron tables rebuilt, both hash-identical

**Date** 2026-10-03 · **Script** `analysis/16_native_and_mapper_tables.py --stamp 20261003_curated_head`
**Datasets** `banc_v888`, `male-cns:v1.0`; source `flywire_FAFB_v783`; mode `exact`
**Outputs** `data/clock_native_and_mapper/{BANC,MCNS}_native_and_mapper.csv` — **unchanged**

## Why

The third step of the re-baseline chain the user asked for (`01 → 03 → 15 → 16 → 23`), and the
honest test of it: `16` reads `14`'s native tables and `15`'s pair tables, so if anything in the
mapping had moved, a tier or an ambiguity census field would move with it. Every gate re-passed and
both files hashed the same as before the run.

## Census, unchanged from the 10-02 third pass

| volume | rows | tiers | ambiguity |
| --- | --- | --- | --- |
| BANC | **213** | claimed 198 · pooled 2 · evidence_reached 7 · not_mapped 6 · `rows_without_own_type` 0 | `mapper_ambiguous_neurons` **0**, `cluster_names_split_across_fafb_types` `{}` |
| male-CNS | **219** | claimed 204 · pooled 15 · `rows_without_own_type` 0 | **10** ambiguous, **8** annotated, unannotated `100133`/`84060`; split names `5thsLNv_LNd6` {5th-LNv 2, LNd_CRY+_ITP+ 2} and `SMP227` {s-CPDN3D 3, s-CPDN3B 2, all-three 1} |

The cross-checks the script refuses to write without: BANC's non-claimed 2+7 equal `10`'s published
nine, neuron for neuron; the native-but-not-claimed 15 equal `08`'s `(A ∪ C) − B`
(`page3_ac_not_b_agreement: 15`); `custom_annotations_written` 6 (BANC, all `not_mapped`, all
without mapper evidence) and 8 (male-CNS, all with); pool tiers sum to §9's 207 / 219.

## Digest gate

```
data/clock_native_and_mapper/BANC_native_and_mapper.csv:  OK  80dabfb42397ffd0…
data/clock_native_and_mapper/MCNS_native_and_mapper.csv:  OK  216881977a77a946…   (since fc11f045…, see below)
```

`23` depends on the second of those: it rebuilds `16`'s table through `16.build()` and compares
row-for-row against the committed file, so a male-CNS drift would have stopped the route-population
export rather than quietly re-writing 245.

## Re-run once more for the folder rename (`--stamp 20261003_rename_check`)

`14`'s and `15`'s output folders were renamed to `data/clock_native/` and `data/clock_mapped/` later the
same day (`2026-10-03_type-mapping-tree-relocated/`), so `16` read those renamed inputs again. Both
digests are unchanged a third time, and the census is the one above — including the 8 MCNS
`custom_annotation` values, which `26` now publishes as part of its 34 (`4c952fab98a7362c…` is the hash
of the two `user_data/` columns `16` reads, re-verified after that file's stale path cells were
re-pointed). `26`'s verbatim gate compares against *this* file, so a drift here would stop the 245-row
export rather than pass through it.

## Grading

`provenance.json` says DROCAT `c50233e` dirty, and — as `16`'s own 10-02 pass argued — the flag does
not reach this run: `grep -c "use_drocat|from comparison|import ui|from ui"` on `16` is **0**. It
reads committed CSVs and two neuron indexes.

## A fourth pass the same evening: `fafb_mapped_type` widened to the mapper's own answer

`--stamp 20261003_double_claim`. The user read the table and asked why `42274`/`94735`/`124307` show
`s-CPDN3D` alone when the type mapper maps them to `s-CPDN3C` **and** `s-CPDN3D`, and why the four
`5thsLNv_LNd6` neurons show one name when both `5th-LNv` and `LNd_CRY+_ITP+` map them. Both are true:
the column printed `03`'s *resolution* of a double claim rather than the mapper's answer, so the
ambiguity `03`'s curated override exists to settle was invisible downstream. The mechanism, the
evidence and the probes are in `2026-10-03_type_mapper-double-claim-column/`; what moved here:

| | before | after |
| --- | --- | --- |
| `MCNS_native_and_mapper.csv` | `216881977a77a946…` | **`fc11f0450eb45bd5…`** |
| `BANC_native_and_mapper.csv` | `80dabfb42397ffd0…` | `80dabfb42397ffd0…` — **byte-identical** |

Seven claimed cells now name two FAFB types (`s-CPDN3C;s-CPDN3D` ×3, `5th-LNv;LNd_CRY+_ITP+` ×4) and
`105297` keeps its three-type cell, so eight cells read multi-valued. The tiers did not move —
`claimed 204 · pooled 15` male-CNS, `198 / 2 / 7 / 6` BANC — because the widening changes the type
label, not which flows are adopted or which neurons are claimed, so §9's counts stand. New census
keys: `double_claimed_neurons` (7 / BANC 0), `mapped_type_cells_naming_two_or_more` (8 / 0),
`unresolved_double_claims` (0 / 0) — a claimed cell naming two types with no `custom_annotation` is
now a refusal, demonstrated on a seeded defect in the new record. BANC being byte-identical is the
check that this is a male-CNS reading and not a general loosening: no BANC neuron is named by two
clock types in its export, so BANC's table could not change.

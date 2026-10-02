# Native clock annotation tables — three CSVs, one per volume

**Date** 2026-10-02 · **Script** `analysis/14_native_clock_annotation_tables.py --stamp native1`
**Datasets** `flywire_FAFB_v783`, `male-cns:v1.0`, `banc_v888` · **Output** `data/native_clock/`

## Question

Which neurons does each volume call a clock neuron *on its own annotation*, named by bodyId — as
a table the article can cite, rather than as a panel on the deck?

## The three tables

| file | rows | columns |
| --- | --- | --- |
| `fafb_circadian_clock.csv` | **242** (21 types) | `bodyId, type, instance, cell_type, super_class, cell_class, hemilineage, post, additional_type(s)` |
| `mcns_native_clock.csv` | **52** (10 types) | `bodyId, type, instance, fafb_clock_type` |
| `banc_clock_annotated.csv` | **213** | `bodyId, type, instance, Class, Sub Class` |

`instance` is populated for all 242 FAFB and all 52 male-CNS rows. **2026-10-02, second pass:**
the male-CNS and BANC tables were cut to the identity columns the article cites — male-CNS lost
`class, superclass, supertype, status`, BANC lost `cell_type, region, proofread, status` and the
four `in_*` criterion flags. The flags are still computed inside `14` (they define the row set and
the census) and `subclass` is still dropped by `prune_empty()` as null in all 52 rows; `group` stays
out by design, being a float-widened numeric cluster id (`11901.0`) rather than an annotation —
the §9 hazard. The mapper-side columns the flags used to carry now live in
`data/clock_native_and_mapper/` (`16`), which is where a reader would look for them.

## Why each set is what it is

- **FAFB 242** is AGENTS.md §0's axiom re-read, not restated: `cell_type == 'circadian_clock'` on
  the v783 index, 21 distinct `type` values, 242 rows summing across them.
- **male-CNS 52** is the curated ten names (`user_data/mcns_native_clock_types.csv`), because
  male-CNS carries no clock value in any of its 53 index columns. Per name: l-LNv 8, s-LNv 8,
  5thsLNv_LNd6 4, LNd_b 4, LNd_c 6, LPN_a 4, LPN_b 2, DN1a 4, DN1pA 8, DN1pB 4.
  **"Separated names"** is the `fafb_clock_type` column: every one of the 52 carries the FAFB
  clock type the mapper claims for it, and the composite `5thsLNv_LNd6` splits 2/2 —
  `12254`+`13531` → `5th-LNv`, `11901`+`14633` → `LNd_CRY+_ITP+`. That split is the same assignment
  `user_data/mcns_double_claimed_assignments.csv` makes from the profiling and find-homologs
  evidence, reached here by a different route.
- **BANC 213** is the union of the four annotations asked for: `Class == 'circadian_neuron'` 162,
  `Sub Class == 'DN3'` 133, APDN3 12, `Sub Class == 'LPN'` 7. Two things fell out of measuring
  rather than assuming:
  - `type == 'APDN3'` (7) is a strict **subset** of `Sub Class == 'APDN3'` (12), so the table takes
    the wider criterion and records it as `in_APDN3`.
  - **The union is exactly A ∪ C = 213, and nothing lies outside it.** BANC's four named
    annotations add no neuron beyond its own `Class` and `Sub Class == 'DN3'` — APDN3 and LPN both
    sit wholly inside `Class == 'circadian_neuron'` (12/12 and 7/7). Sub Class partition of the
    213: DN3 133, DN1p 27, *(none)* 18, APDN3 12, LNd 12, LPN 7, DN1a 4.

## Matches are exact, and that is load-bearing

Every criterion is `==`, never `contains` (AGENTS.md §0). Measured on this data: `contains('LPN')`
on BANC's `type` matches **107** rows, because the column holds 22 peripheral `*_lPN` names
(`DA1_lPN`, `VA4_lPN`, …) that are lateral paired neurons, not the clock LPN nucleus whose whole
population is 7. `contains('DN3')` would fold `APDN3` into `DN3` and make C 145.

## Cross-verification against the deck's own producers

Two of these three sets are already published elsewhere in the repo, by different code, so they
were compared cell for cell rather than trusted:

- `banc_clock_annotated.csv` vs `08`'s
  `records/2026-10-02_type_mapper-banc-clock-sets-sets5/banc_native_annotations.csv`: identical
  213 bodyIds (symmetric difference 0), **0 differing cells** across `type`, `Sub Class` and
  `Class`, and 0 across the `Class == circadian_neuron` flag.
- `mcns_native_clock.csv` vs `13`'s set M in
  `records/2026-10-02_type_mapper-mcns-clock-sets-mcns2/mcns_clock_set_membership.csv`: **the same
  52 bodyIds exactly**.

## Status

DROCAT `6ddc867` at write time — the head has moved repeatedly today, so read provenance per
run (§8). Re-running the script at a later head produced byte-identical files, which is the point: these tables read committed artefacts, so a moving DROCAT head cannot change them. These are index reads, not renders, so the dirty flag does not put the numbers in doubt the
way it does a figure.

**The three CSVs are committed.** `.gitignore` covers `data/raw/*` and `data/processed/*` but not
`data/native_clock/`, and all three together are 48 KB, so they sit under §3's small-text-table
exception rather than as ignored scratch: a count the article cites from them then has a versioned
copy, which matters because the source indexes are pull-built and can move underneath a claim.
`14` still regenerates all three from the committed script.

## Next

If the article cites a count from these tables, the basis sentence belongs in
`ARTIFACT_INDEX.md` §3 — 242 is the §0 axiom, 52 is a curation of names, 213 is A ∪ C.

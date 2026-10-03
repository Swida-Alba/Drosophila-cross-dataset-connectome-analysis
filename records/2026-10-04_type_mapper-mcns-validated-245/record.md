# `MCNS_validated_245.csv` gains `settled_type` — one FAFB clock type per neuron

**Date** 2026-10-04 · **Script** `analysis/26_mcns_validated_245.py --stamp settled_type1`
**Asked for:** "add one more column named `settled_type`, to hold the unambiguous type for each neuron"
(on `data/clock_validated_expanded/MCNS_validated_245.csv` and `…/BANC_validated_196.csv`; `27`'s pass
is in `records/2026-10-04_type_mapper-banc-validated-196/record.md`.)

**Result:** the table is now **245 rows × 9 columns** — `16`'s eight in `16`'s order, plus the derived
ninth. Every one of the 245 settles to exactly one type, and **0 rows are blank**, because each of the 8
cells that names two FAFB types already carries a curated pick. Nothing else in the file moved: the
first eight columns are identical, row for row and cell for cell, to the version this run superseded.

## The rule, and why it lives in `16`

`16.settled_type(annotation, mapped) -> (value, basis)` reads the two columns that already exist and
re-decides nothing:

| basis | value | rows here |
| --- | --- | --- |
| `curated` | `custom_annotation` — a person's double-claim assignment, or `24`'s allocation letter | 34 |
| `mapper_unique` | no annotation and `fafb_mapped_type` names exactly one type | 211 |
| `ambiguous` | two or more types named, nothing has settled it → **blank** | 0 |
| `none` | named by nothing and annotated with nothing → blank | 0 |

Written once in `16` — the module that produces both input columns — and imported by `26` (`load_16()`)
and `27` (which gained the same structural import), so the two tables cannot drift on what "one type per
neuron" means. `AGENTS.md §9` already forbids the shortcut this column invites: **the settled letter is
never the first token of a `;` cell** — the cell is `sorted()`, so a positional read is an artifact of
alphabetical order. Measured on the published table: **5 of the 8 multi-valued cells settle away from
their own first token** — `11901`/`14633` → `LNd_CRY+_ITP+` where the cell begins `5th-LNv`, and
`42274`/`94735`/`124307` → `s-CPDN3D` where the cell begins `s-CPDN3C`. Those five ids are recorded in
`run_manifest.json → census.settled_type_differs_from_cell_first_token`.

| bodyId | male-CNS type | mapper_status | `fafb_mapped_type` | `custom_annotation` | `settled_type` |
| --- | --- | --- | --- | --- | --- |
| 13531, 12254 | `5thsLNv_LNd6` | claimed | `5th-LNv;LNd_CRY+_ITP+` | `5th-LNv` | `5th-LNv` |
| 14633, 11901 | `5thsLNv_LNd6` | claimed | `5th-LNv;LNd_CRY+_ITP+` | `LNd_CRY+_ITP+` | `LNd_CRY+_ITP+` |
| 42274, 94735, 124307 | `SMP227` | claimed | `s-CPDN3C;s-CPDN3D` | `s-CPDN3D` | `s-CPDN3D` |
| 105297 | `SMP227` | pooled | `s-CPDN3B;s-CPDN3C;s-CPDN3D` | `s-CPDN3B` | `s-CPDN3B` |
| 26 rows | `CB4091` / `SMP217` | route_added | *(empty)* | `s-CPDN3C`×14 `s-CPDN3D`×6 `s-CPDN3A`×6 | same letters |

## What the column does NOT make this table

The user's earlier contract — "no more columns than `MCNS_native_and_mapper.csv`" — is now widened by
exactly one column, by the same person, on 2026-10-04. Nothing else about that contract changed:

- `fafb_mapped_type` is still empty on all 26 `route_added` rows, so **claims stay 204**. On those rows
  `settled_type` repeats `24`'s working allocation — a letter the mapper never claimed. `25`'s
  `ready` ×12 / `hold` ×14 grade is still not a column; a letter quoted without it is quoted without
  its strength.
- The three readings stay distinct and the column names its own: `settled_type` = one type per neuron
  for a figure that needs a label; `fafb_mapped_type` = the mapper's whole answer, two types included;
  `mapper_status == "claimed"` = what the mapping adopted.
- The positional-verbatim gate now compares `16`'s eight columns explicitly rather than "all columns of
  the output", which is what lets a derived column exist without the gate comparing the table with
  itself. A header rename upstream is still refused before that, by `EXPECTED_COLUMNS`.

## Digest

| | |
| --- | --- |
| before (2026-10-03, double-claim widening) | `bf85b7a9270928a6…` 245 × 8 |
| after | **`898f676f506594be…`** 245 × 9, 13,894 bytes |
| superseded copy | `archive/2026-10-04_superseded/004043/data/clock_validated_expanded/MCNS_validated_245.csv` |
| unchanged inputs | `16` `fc11f0450eb45bd5…`, `23` `a3b61cc6f9686b22…`, `15` `4e5b85fa0818828c…`, the pack CSV `18feda82eb2d44df…`, and `24`'s two `allocation.csv` (`7d72d218ee64…`, `a95f3a7ccfa5…`) — both readings still give identical letters |
| row-for-row proof | `new.iloc[:, :8].equals(old)` → **True** against the superseded file, and an independent recompute of the rule over the published cells disagrees on **0** rows |

## Gates, demonstrated on seeded defects

Protocol as before: an isolated tree (`/tmp/probe_settled`, 15 real files copied, `DROCAT_ROOT` pointed
at the parent checkout), each case restored afterwards, and the baseline passing before the first
mutation and after the last. Five refusals for `26`, all for the reason under test:

| seeded defect | what it said |
| --- | --- |
| `13531` (claimed, double-named) lost its `custom_annotation` from **both** `16`'s and `23`'s copies | "1 claimed rows settle to nothing (['13531']) — a claimed neuron is named by exactly one type or carries a curated pick" |
| `13531`'s annotation set to `LPN`, which the mapper never named for it | "13531 (5thsLNv_LNd6): settled pick 'LPN' is not one of the FAFB types the mapper named for this neuron (['5th-LNv','LNd_CRY+_ITP+'])" |
| `18706`'s sole named type set to `DN1pZ` in both tables | "1 settled types sit outside AGENTS.md §0's 21 clock types: [('18706','DN1pZ')]" |
| **code mutant**: the column read `(fafb_mapped_type.split(';') or [''])[0]` | "31 rows carry an annotation the settled column ignores: [('103556','s-CPDN3A',''), ('11901','LNd_CRY+_ITP+','5th-LNv'), …]" — it bites on the 26 `route_added` blanks too, not just on the 5 real disagreements |
| **code mutant + data**: annotation emptied on `13531` and the column allowed to fall back to the first type | "1 rows name two FAFB types with no curated pick yet still print a settled type (['13531'])" |

The first mutant deliberately isolates one gate each time: a naive first-token read trips `ignored`
before anything else, so the "guess" case had to keep the annotation path intact — otherwise the case
would have proved nothing.

## Grading

DROCAT `f35e96599c3f`, `drocat_dirty: true`, but this run imports no DROCAT module: it reads `16`'s and
`23`'s committed CSVs, the pack's allocation CSV, the two `24` run-folders' `allocation.csv`, and the
FAFB neuron index through `16.fafb_clock_types()` — so the flag does not reach these numbers. What *is*
working-grade is the content of the 26 letters themselves, which comes from `24` on a dirty tree
(`c50233e`); `settled_type` inherits that limit on exactly those rows and none other.

## Next

1. `16` could publish `settled_type` itself, making one column that `23`/`26`/`27` and any deck script
   read instead of re-deriving. Not done: it changes `16`'s eight-column contract, which `23` compares
   positionally, and the user asked for the column on the two validated tables.
2. If a figure labels neurons by type, read `settled_type`; if it counts what the mapping claims, keep
   reading `mapper_status`. The blank case (`ambiguous`) is currently 0 rows on both tables — a future
   curated assignment that leaves a double claim unsettled shows up as a blank, not as a guess.

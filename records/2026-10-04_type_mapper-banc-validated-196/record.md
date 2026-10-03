# `BANC_validated_196.csv` gains `settled_type` — the same rule, the second table

**Date** 2026-10-04 · **Script** `analysis/27_banc_validated_196.py --stamp settled_type1`
**Asked for:** the same ninth/tenth column asked for on `MCNS_validated_245.csv` — "add one more column
named `settled_type`, to hold the unambiguous type for each neuron" (the male-CNS pass is
`records/2026-10-04_type_mapper-mcns-validated-245/record.md`).

**Result:** **196 rows × 10 columns** — `16`'s nine in `16`'s order, plus the derived tenth. All 196
settle to one type and **0 are blank**: 190 because the mapper named exactly one FAFB clock type, 6
because the curator hand-assigned `SMP217`. BANC has **no** multi-valued cell, so the double-claim path
of the rule is exercised only by the male-CNS table; that asymmetry is the finding, not an oversight.

## The two columns' provenance on this table

| basis | rows | what it read |
| --- | --- | --- |
| `mapper_unique` | 190 | `fafb_mapped_type` names one type: 181 `claimed` + 7 `evidence_reached` + 2 `pooled` |
| `curated` | 6 | `custom_annotation` = `s-CPDN3A` on the six `SMP217` neurons, which `16` records as `not_mapped` — a person settled them, the mapper never reached them |
| `ambiguous` | 0 | would be a cell naming ≥2 types with no pick — BANC has none (`15`'s `double_claimed_neurons: 0`) |
| `none` | 0 | named by nothing and annotated with nothing |

The `settled_type` value is produced by `16.settled_type()`, which `27` now loads by path the way `26`
does, so one rule governs both published tables. `16` also refuses an annotation that is not one of the
types the mapper named; `27` re-checks every settled letter against AGENTS.md §0's 21 types.

**The column does not change what the mapping claims.** `mapper_status` is untouched, so this table
still reads **181 claims** where `16` reads 198, and the six `SMP217` rows stay `not_mapped` while
carrying a settled letter — the same shape as `26`'s 26 `route_added` rows, which settle to `24`'s
working allocation. A caption that counts claims must still cite `15`/`16`; a caption that labels a
neuron may cite `settled_type`.

## Digest

| | |
| --- | --- |
| before (2026-10-03) | `a536759dae46a2c9…` 196 × 9 |
| after | **`88150edbdc1f46ab…`** 196 × 10, 15,807 bytes |
| superseded copy | `archive/2026-10-04_superseded/004048/data/clock_validated_expanded/BANC_validated_196.csv` |
| unchanged inputs | `16`'s BANC table re-verified at `80dabfb42397ffd0…` after the write (the script checks its own source digest precisely so a filter cannot be mistaken for an edit), `user_data/tmvev_banc_unmatched_annotations.csv`, and the cell's `expansion/target_matches.csv` |
| row-for-row proof | `new.iloc[:, :9].equals(old)` → **True**; recompute of the rule over the published cells disagrees on **0** rows |

## Gates, demonstrated on seeded defects

Same isolated tree as `26` (`/tmp/probe_settled`, real inputs copied, each case restored, baseline
passing before and after). Three refusals for `27`:

| seeded defect | what it said |
| --- | --- |
| a `claimed` row (`720575941537261834`) with its `fafb_mapped_type` emptied | "1 claimed rows settle to nothing — a claimed neuron is named by exactly one type or carries a curated pick, so a blank here means those two columns disagree" |
| the same row named `DN1pZ`, a type outside §0's 21 | "1 settled types sit outside AGENTS.md §0's 21 clock types: [('720575941537261834','DN1pZ')]" |
| **code mutant**: the column read its cell's first token instead of the annotation | "6 rows carry an annotation the settled column ignores: [('720575941485617037','s-CPDN3A',''), …]" — on BANC the mutant's failure is the six `SMP217` rows, whose cells are empty, so a positional read settles nothing for a neuron a person did settle |

And one case that must **not** refuse, checked because the blank branch is real: clearing all six
`custom_annotation` values left the script writing cleanly with "190 of 196 rows carry one letter,
6 blank" and basis `{"mapper_unique": 190, "none": 6}`. A blank here means *unsettled*, never *guessed*.

## Grading

DROCAT `f35e96599c3f`, `drocat_dirty: true`; `27` imports no DROCAT module — `16`'s committed CSV, the
curator's `user_data/` table, and the ingested cell's export — so the flag does not reach these
numbers, for the same reason `27`'s 2026-10-03 pass gave. The curator's codes themselves rest on the
`20261003_000849` cell, whose fingerprint is `dc24a1d` **dirty**; that limit is unchanged and is about
which 17 rows leave, not about this column.

## Second pass the same day: the roster now names the reason (stamp `dispositions1`)

`16` began writing the curator's three disposition tokens into `custom_annotation` for exactly the 17
neurons this script removes (`unmatched_fragments` 9 / `unmatched_soma_location` 4 /
`unmatched_excluded` 4 — see
`records/2026-10-04_native-and-mapper-clock-tables/record.md`), so `27` re-ran against the widened
roster. **The published table did not change**: `BANC_validated_196.csv` is byte-identical at
`88150edbdc1f46ab…`, because the 17 tokens sit precisely on the rows this file excludes. What moved:

| | before | after |
| --- | --- | --- |
| `16`'s BANC input digest | `80dabfb42397ffd0…` | `810238738984f7e5…` (17 cells, all in `custom_annotation`) |
| gates | 13 | 16 — each removed row must carry the token for its own code, no token may survive into the 196, and the roster's token count must equal the curator's code count |
| manifest | — | `census.dispositions_in_16 / _removed / _surviving` = 17 / 17 / 0, `disposition_tokens_by_class`, and `custom_annotation_in_16` on every entry of `removed_rows` |

The three new gates were each fired on a seeded defect in the same isolated tree
(`/tmp/probe_disp`, restored between cases): a coded neuron carrying the neighbouring token → "1 coded
neurons do not carry their own token in 16's custom_annotation: [('720575941434192910', 'f',
'unmatched_soma_location')]"; a token on a neuron that survives → "1 disposition rows survived into the
validated table… ; 16 carries 18"; a token cleared from the roster → both that and "16 carries 16
disposition rows but the curator coded 17 — one side moved without the other". A token-count gate alone
would have caught the last case; the token-per-code gate is what catches a *mislabelled* one, which is
the failure that actually misinforms a reader.

Because the roster and this table now state the same disposition twice, the two files cannot disagree
quietly — which is the point of running `27` again rather than leaving the earlier manifest in place.

## Next

1. `16` should publish `settled_type` so both validated tables and any future deck read one column
   rather than re-deriving it — deferred for the reason recorded in `26`'s pass.
2. The six `SMP217` rows are the only place in this table where a settled letter has no mapper evidence
   at all (`16`'s own note says so). If the article labels them, it must say "hand-assigned", exactly as
   it must say "working allocation" for `26`'s 26.

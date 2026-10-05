# 2026-10-05 — `35`: BANC's validated table with the verified addition — 197 + 1 = 198

**Question.** `26` published male-CNS's validated table as the roster verbatim plus its 26
`route_added` rows, claims untouched. BANC now has the same shape of answer: `27`'s 197-row table
(claims 182) and ONE person-verified neuron outside every mapper flow. Can they be published as
one table, the addition settled by `16`'s own rule and graded in the manifest?

**Script.** `python analysis/35_banc_validated_plus_verified.py`. The base is certified against
the 197 run's own manifest (sha match), the pack's letter (`DN1pD`) is traced to `33`'s run bytes
(`evidence_run_sha256` verified on disk), and curation set == pack set == the added set.

**Output.** `data/clock_validated_expanded/BANC_validated_198.csv` — 198 rows × `27`'s eleven
columns, sha256 `b54416237de9…`. The added row, appended last:

```
720575941461367507,SMP540,SMP540,,,false,verified_added,,DN1pD,,DN1pD
```

`mapper_status=verified_added`, `fafb_mapped_type` and `match_annotation` blank (no flow reaches
it, no disposition judges it), `custom_annotation=DN1pD`, `settled_type=DN1pD` (basis `curated` —
the same reading the 6 `not_mapped` SMP217 rows get from their hand-assigned `s-CPDN3A`).

**The name.** `BANC_validated_198.csv` was the frozen morning cut (198 rows / 183 claims, sha
`48b9cd949100…`), archived at `archive/2026-10-05_superseded-validated-198/` in the re-pin step.
This file is a DIFFERENT table under the same count-name: 197 + 1 verified = 198 rows / **182
claims**. The two run manifests disambiguate; every count on this file must name this basis.

**Census.** claims 182 + pooled 2 + evidence_reached 7 + not_mapped 6 + verified_added 1 = 198.
Settled basis: `mapper_unique` 185 + `curated` 7 (the 6 SMP217 + the addition) + `human_retyped` 6
= 198, zero blank. The grade lives in the manifest only: `adopt ready` (backward top-1 unanimous
across all six cells, window call `DN1pD` in all six — never strong — connectivity rank 1 of 21 at
cosine 0.9996, LOO own-rank 1.6), with the window weakness, the `s-CPDN3B/s-CPDN3C` examinee
branches and the `fafb_nblast_match` → FAFB-SMP540 homonym carried as counter-evidence.

**Consumers.** `28`'s pinned `VALIDATED["BANC"]` re-pinned to the new tiers and its docstring
updated; `28 --dry-run` passes on the new table (per-type diffs against the current deck pages are
the documented staleness — pages 3–4 need a render pass that waits for a committed DROCAT tree).
`29`/`31` read the roster, not this table: untouched.

**Claims.** Nothing moves: `15`/`16` stay at 198 claims; this table carries 182 + 1 tier the
mapping never adopted.

**Next.** Deck re-render (pages 3–4) on the new basis when DROCAT is committed; ARTIFACT_INDEX §2
rows for 32–35 (done in this commit's docs sweep).

## Derivation rebuilt to the MCNS alignment (2026-10-05 ~20:31, user instruction)

`26` composes the 245 straight from `16`'s roster; `35` now composes the 198 the same way. The
base is no longer any validated file: it is `16`'s committed roster (drift-checked against a fresh
build) MINUS the removal set certified in `27`'s run manifest — gated by the manifest's own input
sha256, so it cannot apply to a roster that has moved — and the settled column is re-derived for
every surviving row by `16.settled_type()`, never copied. **Continuity witness**: the recomposed
197-row base equals the 197 `27` published (archived at
`archive/2026-10-05_superseded-validated-197/`) cell for cell. The published output is
**byte-identical** (`b54416237de9…`, `unchanged: true` — no supersede, no new file): the
derivation moved, the table did not. `27`'s own table became a workspace intermediate
(`data/type_mapping/FAFB-to-BANC/BANC_clock_revalidated_197.csv`) in the same move, so
`data/clock_validated_expanded/` holds exactly one file per volume, as male-CNS's always has.

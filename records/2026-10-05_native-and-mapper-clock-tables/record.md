# 2026-10-05 — `16` re-run: the two acts of a revalidation split into two columns

**Question.** The curator wrote a FAFB type beside a disposition token for three BANC neurons
(`720575941442027983` → `DN2`, `720575941569161006` and `720575941442149071` → `DN1pD`), by hand and
into `16`'s own output. That shape is not reproducible and not readable by `settled_type()`, so: where
does the assignment belong, and what does the roster look like once it has a home?

**Decision (the curator's, this session).** A rejection and a correction are two facts, so they get
two columns. `custom_annotation` holds a **type** only; the new tenth column **`match_annotation`**
holds the **disposition token**. `16` writes both from `user_data/tmvev_banc_unmatched_annotations.csv`,
which gained `human_verified_type` + `verified_on` for the source of the correction.

**Script.** `python analysis/16_native_and_mapper_tables.py --stamp split-columns-20261005`.

## What changed in the code

| Site | Before | After |
| --- | --- | --- |
| `dispositions(vol)` | returns tokens | returns tokens **and** `human_verified_type`; refuses a type with no code beside it ("a retype is a correction OF a rejected mapping"), an unknown code, a double code |
| `build()` assembly | merged the token into `custom_annotation` | two columns, never merged; refuses a neuron that a **type-assignment file** and the **revalidation file** both name a type |
| `settled_type(annotation, mapped, match="")` | a token in `custom_annotation` → blank | `token + type` → the type with basis **`human_retyped`**; `token alone` → blank, basis `curator_invalidated`; a token left in `custom_annotation` → `ValueError` naming the move |
| the §0 gate | let the 3 tokens through `custom_annotation` | `custom_annotation` must be a §0 clock type; a retype must **differ** from the rejected `fafb_mapped_type` |
| census | `custom_annotations_are_dispositions` | adds `match_annotation_rows`, `human_verified_retypes`, `human_verified_types_by_type`; the old key is kept and now measures **0** on both volumes, which is the shape assertion |

The retype deliberately bypasses the "annotation must be a type whose pool reached the neuron" gate —
that is exactly what the rejection says is wrong — but stays inside §0's 21 names.

## What the two tables now say

`data/clock_native_and_mapper/BANC_native_and_mapper.csv` — **10 columns**, 213 rows:
`custom_annotation != ''` **9** (6 `SMP217 s-CPDN3A` + 3 corrected types), `match_annotation != ''`
**18** (`unmatched_fragments` 10 / `unmatched_soma_location` 3 / `unmatched_excluded` 5), rows with
both **3**, tokens with no type **15**. `MCNS_native_and_mapper.csv` carries the column empty and
`29`/`16` both refuse a token there.

Both hand-written cells the curator left are gone with their typo: `unmached_excluded; DN2` was never
a token any consumer recognised, and the rebuilt value is `DN2` + `unmatched_excluded`. Digest chain:
`a51c6865305c…` (this morning's `s`→`f` re-run) → `69fdc75b4159…` (the hand edit) →
**`1660648d2cd4…`** (this run).

**Measured, not assumed:** the curated source and the run folder's copy still agree on all 77
`(bodyId, branch, code)` triples (`22`'s gate, re-run after this write — 77 = 77, no diff either way),
and the raw export is still `a061de544b56…`.

## Downstream, in this same pass

`27` → `BANC_validated_198.csv` (15 removals, 183 claims, the 3 retyped kept); `26` →
`MCNS_validated_245.csv` republished with the empty tenth column; `29` → 50 BANC rows, the curator
counts now two coverage rows; `31` → the same 12 rows with **derived** disposition counts
(2 of the 66 annotated, 16 of the 127 coarse DN3, 3 corrected); `22` → the `annot7` deck, whose
captions carry `[is DN1pD]`. `21` and `28` pass their dry-run gates and await a render pass.

---

# Second run the same day — the curator's final verification pass

**Question.** The curator then finished the pass: `unmatched_annotation` and `human_verified_type` both
moved (`user_data/README.md`'s row carries the trail), so which of the 22 coded neurons are corrections
and which are rejections, once a verified type may be a **non-clock** one?

**Command.** `python analysis/16_native_and_mapper_tables.py --stamp 20261005_final_curation`.

**Decision.** One curator letter, two tokens. `x` says "the typing is wrong"; what `human_verified_type`
answers decides the token, through `16.token_for(code, verified)` — the only classifier, so `16`, `27`
and any later consumer cannot each re-derive the split:

| the row says | token | `custom_annotation` | `27` |
| --- | --- | --- | --- |
| `x` + a type of §0 (6: `DN2`, `DN1pC`, `DN1pD` ×2, `s-CPDN3A`, `s-CPDN3D`) | `retyped_clock` | that type (basis `human_retyped`) | **keeps** |
| `x` + a `(non-clock)` name (4: `SMP202`, `SMP531`, `CB0386`, `SMP344a`) | `unmatched_excluded` | empty | removes |
| `x` + nothing (2) | `unmatched_excluded` | empty | removes |
| `f` (10) | `unmatched_fragments` | empty | removes |
| `s` (0 — retired this pass, its three rows are `x`) | `unmatched_soma_location` | — | — |

**The two traps this closes.** (a) `set(DISPOSITIONS.values())` is letter-keyed and therefore omits
`retyped_clock`: `21`/`29`/`27` would each have counted the 6 kept neurons as rejections, silently. All
three now read `16.disposition_tokens()`. (b) `27`'s old removal rule was "the type column is empty",
which would have **kept** the 4 non-clock verifications — the strongest rejection in the file read as a
correction. Measured pair on the same roster: filled-column rule 10 kept / 12 removed; token rule
6 kept / **16** removed.

**New refusals, none of them a guess.** A `(non-clock)` name on an `f`/`s` row; a §0 clock name on an
`f`/`s` row (those letters reject the trace, not the typing — recode as `x`); an **untagged** name
outside §0 (a typo or a foreign vocabulary); a type beside a token that is not `retyped_clock`
(`settled_type()` raises, so `26`/`27`/`28` all refuse it); a `retyped_clock` token with an empty type
column. The four non-clock names cannot live in `custom_annotation` — a clock-type cell reading `SMP202`
would state a clock assignment — so they are published per bodyId in
`run_manifest.json → census.BANC.human_verified_nonclock_names`.

## What the table says now

213 rows, **22** tokens (`unmatched_fragments` 10 / `unmatched_excluded` 6 / `retyped_clock` 6) and
**12** typed rows (6 `SMP217 s-CPDN3A` + 6 corrections); rows carrying both **6**; `claimed` still 198 —
every token sits on a claimed row, and no token sits on a `not_mapped` one.
Digest **`1660648d2cd4…` → `33f14dc41c93…`**: 13 cells over 10 rows — 6 rows become `retyped_clock` (3
of them gaining their type, 3 already carrying it from the morning curation), 2 previously-uncoded rows
and the 2 still carrying `unmatched_soma_location` become `unmatched_excluded`, and that token leaves the
live file entirely. `MCNS_native_and_mapper.csv` is byte-identical across the pair (`ff427466ed6c…`), and
the raw export is still `a061de544b56…` after the run copy was resynced line-wise (7 letter fields
differed; nothing else in those 198 rows moved).

## Downstream, in this same pass

`29` → 50 BANC rows, **30 cells over 20 rows** changed: the coverage rows read 22 rejections / 12 typed
rows, and the rejection note now splits `unmatched_excluded` into its 4 named-non-clock and 2 unnamed.
`31` → the same 12 tier rows with **identical** `neurons` counts across all three of today's generations
(`d170b6d6eaad…` → `fbec26a86422…` → `cc6d5e84355b…`) — an `x` answered by a §0 type changes which
column says so, not which tier the neuron sits in; only `curator_coded` and one note moved
(18 of the 127 coarse DN3, 2 of the 66 annotated, 2 of the 14 coarse DN1p).
`26` → dry-run gates pass, `MCNS_validated_245.csv` untouched (`9084fe22cd9b…`).
`27` → **not run on the CSV**, on instruction; its `--dry-run` reads 197 rows / 182 claims and refuses
on its pinned census. `22`, `21`, `28`, `30` → not re-rendered; see
`records/2026-10-05_banc-revalidation-final-pass/` for what each now owes.

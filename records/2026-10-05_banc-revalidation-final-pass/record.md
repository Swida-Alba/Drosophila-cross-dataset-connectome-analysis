# 2026-10-05 — the curator's **final** verification pass: `x` splits into `retyped_clock` and `unmatched_excluded`

**What the user did.** A last read of `user_data/tmvev_banc_unmatched_annotations.csv`, editing
`unmatched_annotation` and `human_verified_type` together, then asking for the two derived columns and
every downstream artefact to follow. The file now codes **22 of 77**: `f` 10, `x` 12, and the letter `s`
**retired** — its three rows became `x`. Two columns were maintained by this session to match:
`annotation_definition` (7 stale cells rewritten to their letter's words) and `verified_on` (7 blanks
filled with 2026-10-05, so every row carrying a `human_verified_type` is dated).

**The new fact in the curation.** Four verified types are **not clock types**, and the curator marks
that in the value itself: `SMP202 (non-clock)`, `SMP531 (non-clock)`, `CB0386 (non-clock)`,
`SMP344a (non-clock)`. So the 12 `x` rows are three readings, not one:

| rows | what the curator said | `16`'s token | settles | `27` |
| --- | --- | --- | --- | --- |
| 6 | the neuron **is** a type of §0 — `DN2`, `DN1pC`, `DN1pD` ×2, `s-CPDN3A`, `s-CPDN3D` | `retyped_clock` | that type, basis `human_retyped` | **kept** |
| 4 | the neuron is a cell type, just not a clock one | `unmatched_excluded` | nothing | removed |
| 2 | nothing offered | `unmatched_excluded` | nothing | removed |

**Why the tag is a data-model question.** `27`'s removal rule was "no `human_verified_type` beside the
code". Read against this pass that rule **keeps the four non-clock neurons** — it cannot tell a
correction from the strongest rejection in the file. Measured on the same roster with the two rules:
filled-column → 10 kept / 12 removed; token → 6 kept / **16** removed. The rule is now
`16.token_for(code, human_verified_type)`, one classifier that `16` uses to write the roster and `27`
uses to read it back, so neither can re-derive the split its own way.

**Second trap, same shape.** Every consumer built its token vocabulary from
`set(DISPOSITIONS.values())` — the *letter* map, three values — which silently omits `retyped_clock`.
`21`'s plate guard, `29`'s coverage counts and `27`'s roster cross-check would each have counted the
6 neurons that stay as rejections. They now read `16.disposition_tokens()` (four). `unmatched_soma_location`
stays in the vocabulary with **0** rows: a retired letter must still resolve, and `27`'s per-code
definition gate was itself a whole-dict equality that a retired code breaks forever — it now checks
code-by-code and prints the retired ones.

**Deliberate refusals added, none of them a guess.** A `(non-clock)` name on `f`/`s`; a §0 clock name on
`f`/`s` (those letters reject the *trace*, not the typing — recode as `x`); an **untagged** name outside
§0; a type beside any token other than `retyped_clock` (`settled_type()` raises, so `26`/`27`/`28` all
refuse); a `retyped_clock` token with an empty type cell.

**What the four names become.** They cannot enter `custom_annotation`: that column is a FAFB clock type
or empty, and a cell reading `SMP202` would state a clock assignment for a neuron the curator just said
is not one. They are published per bodyId in
`records/2026-10-05_native-and-mapper-clock-tables/run_manifest.json → census.BANC.human_verified_nonclock_names`,
and `29`'s rejection note carries the count and the four names in the table itself.

## Both copies of the annotation moved together

`analysis/22_tmvev_unmatched_annotation_scene.py` refuses on any `(bodyId, branch, code)` difference
between this file and the curated cell's `validation/pool_categories_annotation.csv`, blank included.
7 letter fields differed (3 `s`→`x`, 4 blank→`x`); the run copy was rewritten **line-wise** so nothing
else in its 198 rows changed (47,380 → 47,384 bytes), and the raw export is byte-identical
(`a061de544b56…`). Re-measured after the write: 77 = 77, no difference either way.

## Files produced by this pass

| file | before | after | what moved |
| --- | --- | --- | --- |
| `data/clock_native_and_mapper/BANC_native_and_mapper.csv` | `1660648d2cd4…` | **`33f14dc41c93…`** | 13 cells over 10 rows: 6 → `retyped_clock` (3 gaining their type), 4 → `unmatched_excluded`, `unmatched_soma_location` now 0 |
| `MCNS_native_and_mapper.csv` | `ff427466ed6c…` | same | byte-identical |
| `BANC_annotation_breakdown.csv` (`29`) | `b02b7aaa8e19…` | **`96186d1313ee…`** | 30 cells over 20 rows; coverage reads 22 rejections / 12 typed rows |
| `MCNS_annotation_breakdown.csv` | `a01e28dc6258…` | same | byte-identical |
| `BANC_annotation_tiers.csv` (`31`) | `fbec26a86422…` | **`cc6d5e84355b…`** | `neurons` **identical** across all three of today's generations; only `curator_coded` (18 / 2 / 2) and one note |
| `MCNS_annotation_tiers.csv` | `cb1f7e73f131…` | same | byte-identical |
| `data/TMVEV_pipeline_viz_series/03_production_series_reviewed.html` | (r9) | **`0eedc5981955…`** | r10 census in the hovers; the cable-length basis moved from an **edge** hover (which never reaches the HTML — measured: node string 1 occurrence, edge string 0) into the `Morphology Qualification` **node** title |
| `data/clock_validated_expanded/BANC_validated_198.csv` | `48b9cd949100…` | **unchanged, by instruction** | see below |

Re-measured on the final letters, BANC's own `Cable length (nm)`: `f` 68–294 (median 104) against `x`
627–1,815 (median 977) — **no overlap**, and the 55 kept blanks 259–1,150 (median 627) sit across both.
The ranking-column axis still separates cleanly: 0 of 10 `f` rows carry ranking columns, 12 of 12 `x`
rows do. The 4 non-clock answers are the longest of the `x` set (935–1,815, median 1,401).
`size ≤ 0` touches 13 of the 77 (8 empty-coded, 4 `x`, 1 `f`) of the 28 in the cell's 198 rows.

## `27` is deliberately NOT republished

The user's instruction: "Don't update `data/clock_validated_expanded/BANC_validated_198.csv` now."
`--dry-run` on the new roster, with the token rule, measures **16 removals → 197 rows / 182 claims**
(6 `retyped_clock` kept) and refuses on its pinned `EXPECTED` census — coded 22 / retypes 6 / failures 16
/ kept 55 against 18 / 3 / 15 / 59, and 197 rows / 182 claims against 198 / 183. That refusal is the
designed behaviour: the deliverable's *name* encodes the count, so a re-run is a rename
(`BANC_validated_197.csv`) plus a re-pin, and it moves deck pages 3–4 and `28`'s BANC basis with it.
Nothing in this pass touched the file or its record.

## Provenance: a clean tree that does not earn a clean number

DROCAT moved to **`007b862c`, worktree clean** during this pass (a sibling's commit landed), and
`16`/`29`/`31`'s `provenance.json` all read `drocat_dirty: false` — the first clock-table run in this
project on a committed tree. It changes nothing quotable: `16` reads `14`'s and `15`'s exports, which
were produced on dirty trees, and §8's own trap is exactly this — *a compose-only re-run can flip the
flag without earning it*. The binding constraint stays "re-run 01→08 + 14/15 on a stable head", and the
pending renders (`21`/`22`/`28`) are now the ones that could be produced clean for the first time.

## Still owed (not defects, unfinished work)

- `22` → the live deck is `annot7` over 18 neurons; 22 are now coded, so **4 portraits are new** (two of
  them clock answers, two `(non-clock)` ones), and the grid `annot7` states in its own note line
  (`3 x 6` = 18 slots) no longer holds them — `stated_grid()` inheritance must be inspected, not trusted,
  on a `--skip-render` rebuild. A `(non-clock)` caption (`[is SMP202 (non-clock)]`) is a shape this deck
  has not carried: it is ASCII-safe for the preview canvas, but it prints a name the roster does not hold.
- `21` → the roster page plates 6 neurons on a corrected type instead of the mapper's letter (3 more than
  `annot7`'s basis). `21` now **prints and files** that list (`plated_on_corrected_type`) instead of a
  count living in prose. Note the reading it will draw: the 4 non-clock neurons still plate on
  `fafb_mapped_type`, because a rejection with no clock answer keeps the row the mapper claimed — the
  curator's own answer for them is "not a clock neuron", so this is the one place the 213-roster page
  shows a neuron the curation rejects. Worth a decision before the next render.
- `28`/`30` → the validated plate and grid sit on the frozen 198 table; they move with any `27` re-run.
- AGENTS.md §9's published BANC basis stays **198** until a curator adoption says otherwise.

Records: this pass's `16` run is documented in `records/2026-10-05_native-and-mapper-clock-tables/`
(second section), `29`/`31` write their own records, and the curation history of the file is
`records/2026-10-03_tmvev-banc-unmatched-annotation/` →
`records/2026-10-05_banc-human-verified-type-assignments/` → this one.

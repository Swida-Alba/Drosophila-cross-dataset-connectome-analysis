# 2026-10-05 — three `wrong typing` neurons given a human-verified FAFB type, hand-written into `16`'s roster

**What was done, and where.** The curator wrote a **type beside a disposition** into
`data/clock_native_and_mapper/BANC_native_and_mapper.csv`'s `custom_annotation` for the three BANC
neurons they had coded `x` (wrong typing):

| bodyId | BANC's own `type` | mapper's `fafb_mapped_type` | code in the curated table | human-verified type | the cell now reads |
| --- | --- | --- | --- | --- | --- |
| `720575941442027983` | `DN1pA` | `DN1pA` | `x` | **`DN2`** | `unmached_excluded; DN2` |
| `720575941569161006` | `CB1709` | `s-CPDN3C` | `x` | **`DN1pD`** | `unmatched_excluded; DN1pD` |
| `720575941442149071` | `CB2568` | `s-CPDN3C` | `x` | **`DN1pD`** | `unmatched_excluded; DN1pD` |

Both names are legal §0 values (`DN2`, `DN1pD` ∈ the 21), and each already claims other BANC neurons
on the mapper's own authority — `fafb_mapped_type == 'DN2'` 2 rows, `== 'DN1pD'` 5 rows — so a
human-verified type lands in a row the plate already draws, not in a new one.

This is the **first cell in this repo's history that holds both value classes** of that column.
`AGENTS.md` §9 and §7 row 16 state the opposite as a rule ("either the curator's settled letter **or**
one of the three dispositions… a neuron cannot carry both kinds"), so the files that enforce it are
now disagreeing with the data — measured below, and **not changed** at the curator's instruction.

## Measured state of the file

- Digest `a51c6865305c…` → **`69fdc75b4159…`**, 4 rows differ from HEAD (these 3 + my `s`→`f`
  propagation on `720575941492682471`, which came from `16`'s own re-run).
- `custom_annotation != ''` is **24** cells: **15** are an exact disposition token, **3** are the new
  combined cells, **6** are the `SMP217 → s-CPDN3A` assignments. Blank 189.
- The curated table (`user_data/tmvev_banc_unmatched_annotations.csv`) now codes **18**: `f` 10 /
  `s` 3 / `x` 5. The 18th is `720575941442027983`, added today; its `annotation_definition` cell was
  still the *blank* row's wording, and was corrected to `wrong typing` so one code means one thing.
  Both copies of the codes are in step (`22`'s `(bodyId, branch, code)` gate: 77 = 77, no diff), and
  the raw export is still `a061de544b56…`.

## Two defects sit inside the edit itself

1. **`unmached_excluded` is misspelled** (missing the `t`) on the `DN2` row. Measured: it is not a
   member of `16.DISPOSITIONS.values()`, so no consumer recognises it as a disposition at all — that
   row's `x` is currently visible only through the curated table, not through the roster.
2. **`16` did not refuse the shape it was shown.** `16.build("BANC", …)` runs clean (measured),
   because its both-kinds guard tests `custom_annotation in set(DISPOSITIONS.values())` — an *exact*
   membership test that a `;`-joined cell walks straight past. The guard that §9 cites as the reason
   a token and a type cannot meet is therefore blind to this cell, while `settled_type()`, which is
   the function the figures actually consume, is not:

   ```
   settled_type('unmached_excluded; DN2',        'DN1pA')   → ValueError: settled pick … is not one
                                                                of the FAFB types the mapper named (['DN1pA'])
   settled_type('unmatched_excluded; DN1pD',     's-CPDN3C')→ ValueError (same shape)
   ```

   `27 --dry-run` refuses and names all three cells as "do not carry their own token", plus its
   pinned census (`16` carries 15 disposition rows, the curator coded 18). `29` and `31` still pass:
   they count a cell as *coded* by emptiness, so they see 24 and never ask what the two parts mean.

## The question this edit actually raises (unanswered on purpose)

An `x` said *the mapping's type is wrong*. Naming the right type says *the neuron is in the clock
population after all*. Those two readings give different published tables, so the choice is the
curator's and the numbers are here to make it:

| reading | `27`'s validated table | claims | what a human-verified neuron does |
| --- | --- | --- | --- |
| **A** — a code is a removal, the type is only a note | 213 − 18 = **195**, and the file's own name changes | 198 − 18 = **180** | leaves the population; its type is recorded nowhere a figure reads |
| **B** — a code invalidates the *mapping*, the human type keeps the neuron | 213 − 15 = **198** | 198 − 15 = **183** | stays, plated under `DN2` / `DN1pD` instead of the mapper's `DN1pA` / `s-CPDN3C` |

Reading B is what the cell's shape implies (why name a type you intend to delete?), and it is the one
that moves pixels: the three neurons change plate row, so `28`'s validated plate and the nine-panel
grid re-draw, and `22`'s deck caption for them would need a "wrong typing → DN1pD" reading beside the
class hue. Reading A is what every gate in the repo implements today.

## Reproducibility gap (§3)

`BANC_native_and_mapper.csv` is `16`'s **output**, and the provenance of its `custom_annotation`
column is three named inputs — `banc_mapped_type_annotations.csv`, `mcns_mapped_type_annotations.csv`,
`tmvev_banc_unmatched_annotations.csv` — none of which carries these three assignments. Measured: a
`16` re-run writes bare `unmatched_excluded` on all three rows, i.e. **the next run erases this
curation.** Per §3 ("no manual edits of derived data") the assignments need a `user_data/` home before
anything downstream is rebuilt; `banc_mapped_type_annotations.csv` is the nearest existing file but its
own rule refuses this case — `16` rejects a type that is not one of the pools that reached the neuron
unless the row is `not_mapped`, and all three rows here are `claimed`. So a new file (or a stated
third rule) is required, and it is listed below rather than invented here.

## Resolved the same evening — what was done with the list below

The curator answered the fork directly: **keep them, retyped**, and put the types in this curated file
rather than in `16`'s output. So the hand-written cells above are gone (with their typo), and the
schema followed: `16` now writes a tenth column `match_annotation` for the tokens and keeps
`custom_annotation` for types, with basis `human_retyped`; `27` → `BANC_validated_198.csv` (its script
renamed with it); `26` publishes the column empty for male-CNS; `29`/`31` count the two columns
apart; `22`'s `annot7` deck carries `[is DN1pD]` in the caption and the scene label. The run records
are `2026-10-05_native-and-mapper-clock-tables/`, `…_type_mapper-banc-validated-198/`,
`…_type_mapper-mcns-validated-245/`, `…_type_mapper-annotation-{breakdown,tiers}/` and
`…_type_mapper-tmvev-unmatched-annotation-scene-annot7/`. **Open:** `21`/`28` await a plate re-render
on the 198 basis (dry-run green; deltas measured — `DN1pA` 9→8, `DN2` 2→3, `DN1pD` 5→7, `s-CPDN3C`
20→19), which needs the plate deck closed in PowerPoint and, for quotable pixels, DROCAT committed.

## Files that must move when this is propagated (listed, not touched)


1. `user_data/` — a source for the three assignments, or `16` cannot reproduce them.
2. `analysis/16_native_and_mapper_tables.py` — `DISPOSITIONS` shape, `settled_type()` (a token + a
   type must settle to the type with a named basis, not raise), the both-kinds gate (exact-membership
   test → parse the cell), and its `--stamp` docstring §"What `custom_annotation` can hold".
3. `analysis/27_banc_validated_196.py` — `EXPECTED` (17→18, 60→59, 196→195, 181→180 under reading A),
   `OUT_NAME`, and which cells count as a removal under reading B.
4. `analysis/29_annotation_breakdown.py` / `31_annotation_tiers.py` — `curator-coded rows` gains a
   third class; `31`'s hardcoded "removes all 17" and the per-tier disposition counts.
5. `analysis/28_validated_plate_and_grid.py` — `{"BANC": … "neurons": 196}` and the plate/grid pages
   (a re-render), plus `21`'s roster basis.
6. `analysis/22_tmvev_unmatched_annotation_scene.py` — the coded population is 18 now (rendered as
   `annot6`); under reading B the deck should show the corrected type beside the class.
7. `user_data/README.md`, `AGENTS.md` §7 rows 16/27/29/31 + §9, `ARTIFACT_INDEX.md` §2 rows for
   `16`/`27`/`29`/`22` + the disposition register (row **17**), `records/README.md`.
8. `data/TMVEV_pipeline_viz_series/03_production_series_reviewed*` — the `Validated Mapping` hover's
   213 − 17 / 181 claims.

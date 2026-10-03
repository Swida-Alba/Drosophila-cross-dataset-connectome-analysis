# `27` — BANC's clock population with the curator's 17 revalidation failures removed

**Date** 2026-10-03 · **Script** `analysis/27_banc_validated_196.py`
**Inputs** `data/clock_native_and_mapper/BANC_native_and_mapper.csv` (`16`, 213 rows / 9 columns),
`user_data/tmvev_banc_unmatched_annotations.csv` (`22`, 77 rows),
`data/type_mapping/full-map TM VEV/type-map-validation_FAFB_to_BANC_family_curated_20261003_000849/expansion/target_matches.csv`
(968 rows) + that cell's `parameters.json`
**Output** `data/clock_validated_expanded/BANC_validated_196.csv` — **196 rows × `16`'s 9 columns,
14.2 kB, SHA-256 `a536759dae46…`** · `records/2026-10-03_type_mapper-banc-validated-196/{run_manifest.json, provenance.json}`

**Asked for:** "based on `user_data/tmvev_banc_unmatched_annotations.csv` and
`BANC_native_and_mapper.csv`, remove the 17 unmatched and user-revalidation-failed neurons, and write a
**BANC_validated_196.csv** beside the MCNS one."

## The 17, and the 60 that are not

The annotation table disposes of all 77 `unmatched` pool targets, and only a non-empty
`unmatched_annotation` is a verdict *on the neuron*:

| code | curator's definition | rows | all in `16`'s 213? | removed |
| --- | --- | --- | --- | --- |
| `f` | fragments only | 9 | yes, all `claimed` | **yes** |
| `s` | wrong soma location | 4 | yes, all `claimed` | **yes** |
| `x` | wrong typing | 4 | yes, all `claimed` | **yes** |
| (empty) | "fits the morphology of the branch (no morphological defect; **the miss is the ranking, not the trace**)" | 60 | yes | **no — kept** |

213 − 17 = **196**. The reading that was easy and wrong was to treat the empty cells as "not
reviewed" and drop all 77; the definition column says otherwise, and the script now fails if that
definition string changes (`the empty code's definition changed … the 60 neurons survive BECAUSE it
says the miss is the ranking`).

All 17 were `claimed`, so this table carries **181 claims where `16` carries 198**. The 77 rows carry
77 distinct bodyIds — measured, not assumed, since the file's unit is `(branch, neuron)` and one
neuron unmatched on two branches would have carried two verdicts and made "17" ambiguous.

## Which rows the plate loses

Per §0 FAFB row (the plate's row key), counting neurons whose `fafb_mapped_type` names it:

| FAFB row | 213 basis | 196 basis | Δ |
| --- | --- | --- | --- |
| `s-CPDN3D` | 40 | 34 | −6 |
| `s-CPDN3A` | 30 | 25 | −5 |
| `s-CPDN3C` | 22 | 19 | −3 |
| `s-CPDN3E` | 17 | 15 | −2 |
| `LPN` | 7 | 6 | −1 |
| `s-CPDN3B` | — | — | **0** |

Reach-side totals: 207 → 190. BANC `type` count is **43 both sides** — 12 types lose a neuron
(`CB1791` −4, `CB3508` −2, `CB3764` −2, and `CB1215, CB1709, CB2438, CB2568, CB2901, CB2989, CB3449,
CB3765, SMP229` −1 each) and **no type empties**, so a re-plate changes counts, not rows. `21`'s deck
pages 5–6 draw the 213, so they are the figures this table would change — they are not touched here.

## The run is the witness, not the CSV's own claim

`16`'s table says a neuron is claimed; the annotation says the run left it `unmatched`; those are
different axes, so each of the 77 was checked against the cell's own `expansion/target_matches.csv`:

- all 77 appear there with `pool_category == 'unmatched'`, and the run's `target_type` equals the
  annotation's `branch_target_type` on **77/77** rows;
- **each of the 17 appears exactly once in that export and has no non-`unmatched` row** — a neuron the
  same cell verifies elsewhere would have been deleted while its own run still claims it, and the
  script refuses that case;
- the annotation's `branch_source_type` is the **branch under consideration**, not the run's
  `primary_source_type` — they agree on only 22/77 (e.g. `720575941442027983`, branch `DN1pA`,
  `primary_source_type` `DN2`). Joining on the wrong pair of columns would have looked like 55 stale
  rows, so the join used here is `(target_bodyId, target_type)` and the source-type columns are
  reported side by side rather than equated.

## The codes are not arbitrary — measured against BANC's own index

The annotation carries `cable_length_nm_banc_index` and `size_as_published_in_pool_categories`, which
`22` pulled from BANC's index rather than from the mapping, so they are independent of the curator's
eye:

| code | cable length (nm): min / median / max | rows with no ranking columns |
| --- | --- | --- |
| `f` | 68.29 / **102.40** / 294.50 | **9 of 9** |
| `s` | 113.53 / 884.42 / 1045.85 | 1 of 4 |
| `x` | 713.75 / 970.52 / 1140.16 | 0 of 4 |
| kept (empty) | 258.77 / **646.99** / 1814.93 | 2 of 60 |

All 9 fragments are under 300 nm and only 3 non-`f` rows are shorter than the longest fragment, so
"fragments only" tracks a real trace deficit (median 6× below the kept set), and every one of them has
**no** `rank_union_rank`/`jaccard_rank` at all — the run scored no best source for a stub. One
`720575941453998919` (`CB3765`) carries a **negative** published size, `−48,303,872`. Worth naming in
the other direction too: `720575941492682471` (`CB2438`) is 113.5 nm like a fragment but coded `s`
(wrong soma location), so cable length is corroboration, not the definition.

## The 17

| code | bodyId | BANC type | FAFB row | BANC Class / Sub Class | cable nm | size ≤ 0 | rank_union / jaccard / invaders | the curator's words |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `f` | 720575941434192910 | `CB1791` | `s-CPDN3A` | — / DN3 | 240.01 | no | — / — / — | fragments only |
| `f` | 720575941537522714 | `CB1791` | `s-CPDN3A` | — / DN3 | 104.64 | no | — / — / — | fragments only |
| `f` | 720575941646523080 | `CB1791` | `s-CPDN3A` | — / DN3 | 294.5 | no | — / — / — | fragments only |
| `f` | 720575941453998919 | `CB3765` | `s-CPDN3D` | circadian_neuron / DN3 | 102.4 | yes | — / — / — | fragments only |
| `f` | 720575941522052791 | `CB3764` | `s-CPDN3D` | circadian_neuron / DN3 | 71.76 | no | — / — / — | fragments only |
| `f` | 720575941599714752 | `CB3508` | `s-CPDN3D` | circadian_neuron / DN3 | 70.53 | no | — / — / — | fragments only |
| `f` | 720575941660346704 | `CB3764` | `s-CPDN3D` | circadian_neuron / DN3 | 237.37 | no | — / — / — | fragments only |
| `f` | 720575941504744939 | `CB2989` | `s-CPDN3E` | circadian_neuron / DN3 | 68.29 | no | — / — / — | fragments only |
| `f` | 720575941556631123 | `CB2901` | `s-CPDN3E` | circadian_neuron / DN3 | 72.1 | no | — / — / — | fragments only |
| `s` | 720575941433226711 | `SMP229` | `s-CPDN3A` | — / DN3 | 1045.85 | yes | 71348.0 / 16.0 / 14.0 | wrong soma location |
| `s` | 720575941492682471 | `CB2438` | `s-CPDN3C` | circadian_neuron / DN3 | 113.53 | no | — / — / — | wrong soma location |
| `s` | 720575941450021813 | `CB3508` | `s-CPDN3D` | circadian_neuron / DN3 | 834.1 | no | 121767.0 / 676.0 / 99.0 | wrong soma location |
| `s` | 720575941552883262 | `CB3449` | `s-CPDN3D` | circadian_neuron / DN3 | 934.74 | yes | 123877.0 / 264.0 / 93.0 | wrong soma location |
| `x` | 720575941482320579 | `CB1215` | `LPN` | circadian_neuron / LPN | 713.75 | yes | 129750.0 / 1415.0 / 106.0 | wrong typing |
| `x` | 720575941507576229 | `CB1791` | `s-CPDN3A` | circadian_neuron / DN3 | 922.66 | yes | 4946.0 / 58.0 / 46.0 | wrong typing |
| `x` | 720575941442149071 | `CB2568` | `s-CPDN3C` | circadian_neuron / DN3 | 1140.16 | no | 51015.0 / 68.0 / 66.0 | wrong typing |
| `x` | 720575941569161006 | `CB1709` | `s-CPDN3C` | circadian_neuron / DN3 | 1018.37 | no | 121511.0 / 102.0 / 99.0 | wrong typing |

Rendered from `run_manifest.json → removed_rows`, which the script writes from the two input tables
joined on `target_bodyId = bodyId` — every field here comes from a file, none is retyped. Note the
`s-CPDN3B` row is absent: **none of the 16 `s-CPDN3B`-claimed BANC neurons (`CB1011` 9, `CB3252` 4,
`CB1338` 3) was coded at all**, which is worth stating because B is the letter the male-CNS internal
frame preferred for `CB4091` (`24`'s record §9) and the FAFB-annotated frame kept answering C.

## Gates — 20 collected refusals raised through one aggregate stop, each demonstrated on a seeded defect

The same protocol as `26`: an isolated copy of the tree (`/tmp/probe27`, real inputs copied, then
restored), each mutation run against the script, the restored baseline passing again. All fired.

| seeded defect | what `27` said |
| --- | --- |
| an unknown code `z` | "unknown annotation code(s) ['z'] — a code this script does not know must not be silently kept or dropped" |
| `f` re-defined as "fragments only (v2)" | "a code carries more than one definition, or not the recorded one" |
| the empty code's definition changed to "not reviewed" | "the empty code's definition changed … the 60 neurons survive BECAUSE it says the miss is the ranking" |
| one annotation row duplicated | "repeats a target_bodyId, so one neuron would carry two verdicts" |
| one `f` rescinded (16/61) | "coded 16 failures / 61 kept, expected 17 / 60" + "197 rows … expected 196" + "182 claims, expected 181" |
| a coded id absent from the run's export | "not `unmatched` rows in the run's own target_matches.csv" |
| `branch_target_type` falsified | "disagrees with the run's target_type on 1 rows: [('…', 'NOTATYPE', 'CB1791')]" |
| a coded id removed from `16`'s roster | "not in 16's 213-row table … the annotation was read off a mapping the published roster no longer has" |
| a coded neuron flipped to `pooled` in `16` | "16's BANC claim count is 197, not the published 198" |
| `16`'s header renamed | "16's live header is […], not the expected nine […]" |
| `16` grown to 214 rows | size, claim count, output size and duplicate-id gates all four fire |
| the run's row for a removed neuron set to `verified` | "not `unmatched` rows in the run" + "a removed neuron also has a non-`unmatched` row" |
| an extra `verified` row added for a removed neuron | same second clause: it would delete a neuron the cell still verifies |

Plus the positive checks, run independently of the script afterwards: 9 columns equal to `16`'s and in
its order, 196 rows, `213 − 17 = 196`, no coded failure survives, all 60 kept present, the surviving
rows **verbatim and in `16`'s order**, no duplicate bodyId, `claimed 181 · pooled 2 ·
evidence_reached 7 · not_mapped 6 = 196`, the 6 `SMP217 → s-CPDN3A` hand assignments intact,
`43` BANC types both sides, and `16`'s file still `80dabfb42397ffd0…` after the run.

## What did NOT move

`16`'s and `15`'s published tables are untouched — this script only reads them, and `16`'s digest is
re-checked after the write. So **BANC's claim basis in the article stays 198** (§9), and a caption
"BANC maps 198 clock neurons" still cites `15`/`16`, not this file. This table is a *validated
population*: 196 neurons, of which 181 carry a claim. Making 181 the published claim count is a
separate act — a `user_data/` exclusion list consumed by `03`, then `15 → 16`, and re-cutting deck
pages 3 and 6.

Also untouched: the 60 empty-coded neurons, which are still `unmatched` in the run. The correct
statement about them is the curator's own: the top-N window missed them, their morphology fits. That is
§9's positional-window shape seen from the target side, and `24` met the same thing on the male-CNS
side (`CB1798`/`CB2021` top-1s at `in_branch=False`).

## Grading

`27` runs no DROCAT module — it reads two committed CSVs and one ingested run's export, so
`provenance.json`'s `drocat_dirty: true` (`8116216cefe8`, `v4.5.0`) does not reach these numbers, the
same argument `16` and `26` make. **The annotation itself, however, rests on a dirty tree**: that cell's
`parameters.json → input_fingerprint` is `git_rev dc24a1d`, `git_dirty: true`, scanned universes
137,871 sources / 142,443 targets. The 17 removals are therefore a curator's reading of a
working-generation run; re-running the cell on a clean head and re-reading the 77 is what makes them
quotable (§5). Nothing in this record claims otherwise.

## Next

1. Decide whether 181 becomes the published BANC claim count (a `user_data/` exclusion file +
   `03 → 15 → 16`, then deck pages 3 and 6). If it does, `MCNS_validated_245.csv` and this file are no
   longer comparable: one keeps the mapping's 204 and annotates around it, the other subtracts from it.
2. The two tables would read better as a pair if both stated a basis column — but `26`'s eight and
   `27`'s nine columns were asked for, so the basis lives in `ARTIFACT_INDEX.md` §3, not in a cell.
3. Re-derive the 77 dispositions after a clean-head `family` `curated` run; then this script's digest
   gate on `target_matches.csv` changes and the codes must be re-checked neuron by neuron, not
   inherited.

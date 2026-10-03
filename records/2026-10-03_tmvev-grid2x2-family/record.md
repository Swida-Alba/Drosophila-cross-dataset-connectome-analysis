# 2026-10-03 — TM VEV 2×2, family mode, `{banc_v888, male-cns:v1.0} × {curated, full}`

**Question.** Does the type mapper's `route_scope='full'` buy verified evidence, or only rows?
And how much of the 2026-09-28 matrix's reading survives the nine days of mapper, morphology and
TM VEV fixes that have landed since?

**Script.** `analysis/20_run_tmvev_grid2x2.sh` (queue dir `DROCAT/local_data/tmvev-grid2x2-20261003`,
four cells, strictly sequential, each preceded by `wait_quiet()`). Read out with
`scripts/verify_tmvev_run_exports.py` and by the ad-hoc comparison recorded below. Plan:
`_plan/plan-tmvev-family-curated-banc-full-mcns.md`.

**Provenance caveat before anything else.** This folder's `provenance.json` says
`drocat_sha: 2f3da73, drocat_dirty: false` because that was the tree *when the record was written*
(06:00, six minutes after cell 4 finished). It certifies **cell 4 only**. Cells 1–3 ran on earlier heads and each
carried `git_dirty: true` in its own `parameters.json`; per §8 the authority for a run is that run's
`input_fingerprint`, never a provenance file written afterwards by a different session.

**Datasets.** source `flywire_FAFB_v783`, targets `banc_v888` and `male-cns:v1.0`, types
`circadian_clock` (§0's 242 neurons, 21 types), `--mode family`, `--route-scope curated|full`.

## The four cells

`started` below is what `20` writes on **completion** (the column is mis-named — see Defects);
the run's own start is the folder stamp. Times are the `pipeline_progress.jsonl` ladder sum.

| # | target | scope | run folder | head at launch | dirty at launch | exit | ladder | scenes | auditor |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `banc_v888` | curated | `…_FAFB_to_BANC_20261003_000849` | `dc24a1d` | 5 | 0 | 4,636 s | 21 | **0 FAIL** |
| 2 | `male-cns:v1.0` | curated | `…_FAFB_to_MCNS_20261003_012612` | `5c6b4fe` | **0** | 0 | 3,507 s | 21 | **0 FAIL** |
| 3 | `banc_v888` | full | `…_FAFB_to_BANC_20261003_023027` | `5c6b4fe` | 6 | 0 | 6,208 s | 21 | **0 FAIL** |
| 4 | `male-cns:v1.0` | full | `…_FAFB_to_MCNS_20261003_044418` | `4117338`¹ | 5¹ | 0 | 4,197 s | 21 | **0 FAIL** |

¹ Cell 4's own fingerprint is the authority: `git_rev = 2f3da73`, **`git_dirty = False`**. The runner
sampled HEAD three seconds before the sibling's commit `2f3da73 feat(ratio-lane)…` landed, so the two
records disagree by a commit boundary, not by a defect. **Cell 4 is the first cell in this article
produced on a committed, clean tree**; cells 1–3 are `drocat_dirty: true` and §5 does not grade them
as quotable even though cell 2 started clean (`git_dirty_at_start: False` at `5c6b4fe`) and was made
dirty mid-run by the same refill work.

**Three distinct heads across four cells** — the runner said so LOUDLY, as designed. Comparability
was *measured*, not assumed: the intervening commits (`5c6b4fe`, `730728b`, `4117338`, `2f3da73`)
touch `scripts/TypeLevelRefill.py`, `src/type_level_refill.py`, `src/connection_ratio_paths.py`,
`src/paths_pair_report.py`, `src/coana.py`, their docs and tests. Probing the entry point by module
load at `2f3da73` — `importlib` on `scripts/RunMappingValidation.py`, no `__main__` — loads
`comparison.mapping_validation` and **none** of those. So all four cells ran the same validation code
where it matters; cite per cell, never as one certified matrix.

## Reading 1 — the bug-fix delta (same target, same mode, same scope, 09-28 vs now)

**`banc_v888` / family / curated** vs `…/FAFB-to-BANC/TM VEV/type-map-validation_FAFB_to_BANC_family_20260928_053740`:

| | 09-28 | 2026-10-03 |
| --- | --- | --- |
| adjudicated rows / distinct src / distinct tgt | 223 / 223 / 80 | 223 / 223 / 80 |
| verdicts | vs 16 · v 111 · b 55 · u 41 | vs 15 · v 111 · b 54 · u 43 |
| verified-tier rows | 127 | 126 |
| `source` coverage | 242 · 71 · 50 · 121 | identical |
| `target` coverage | mapped 200 · pool **198** · cand-only 84 · holes 0 | mapped 200 · pool **198** · cand-only **86** · holes 0 |

219/223 per-neuron verdicts identical. The **4 movers are all one grade *down*, all in the CPDN3
block**: `s-CPDN3A→CB1791` (verified→borderline; verified_strong→verified), `s-CPDN3D→CB3192` and
`s-CPDN3C→CB3095` (borderline→unmatched). `reached_as_candidates_only` moved 84→86, exactly the two
demotions out of adjudication — one mechanism, not drift.

**`male-cns:v1.0` / family / curated** vs `…_MCNS_family_20260928_020058`: **no movement at all.**
223 rows, 212 source neurons, 116 targets, the same verdict distribution (vs 51 · v 140 · b 26 · u 6),
**all 212 per-neuron verdicts identical**, and a byte-equal `set_coverage` on both sides including the
same 15 `family_material` ids, `reached_as_candidates_only 27` and `holes 5`. The only difference is
the two new columns.

**The 09-28 auditor FAIL did not repeat.** DROCAT `cb1221a` (2026-09-28 22:43, *pin tie-block cut
determinism — ties resolve by the chain's bodyId term*) is not in `8bd99e6`, the tree the 09-28 matrix
ran on, and is in HEAD. Today the same auditor on the same 09-28 folder reports exactly one FAIL and it
is schema drift (`-['route_basis','via_mid']` on `validation_results.csv`, `pair_summary.csv`,
`mapping_export.csv`) — the positional top-N tie-block check no longer fires.

**Cost moved in opposite directions**, so no queue-wide speedup may be claimed: BANC 7,653→4,636 s
(−39 %, because 5e 3,485→806 s and scenes 1,478→530 s), male-CNS 2,935→3,507 s (**+19.5 %**, 5e
756→1,017 s and scenes 414→558 s). Candidate mechanism — skeleton/render cache state against a
4,063-neuron volume vs a 172,516-neuron one — **not tested**; it stays a question, not a finding.

## Reading 2 — the scope question, BANC (cells 1 vs 3)

`mapping_export.csv` 39 → **51 pairs**; all 12 additions carry `route_basis == 'composed'` with
`via_mid` ∈ {`male-cns:v1.0` ×6, `hemibrain:v1.2.1` ×5, **`banc_v626` ×1**}. Curated is 39/39 `direct`
with empty `via_mid`.

| | curated | full |
| --- | --- | --- |
| rows / distinct src / distinct adjudicated tgt | 223 / 223 / 80 | 275 / **227** / 89 |
| verdicts | vs 15 · v 111 · b 54 · u 43 | vs 15 · v 114 · b 57 · **u 89** |
| verified-tier rows | 126 | **129 (+3)** |
| `mapped_target_set` / `in_branch_pool` | 200 / **198** | 216 / **205** |
| `reached_as_candidates_only` / `holes` | 86 / **0** | 103 / **7** |

Of the 52 rows full adds: **46 `unmatched`, 3 `verified`, 3 `borderline`**. The 3 verified belong to
source neurons with *no* verified tier under curated (0 of 3 pre-existing): two
`LNd_CRY+_ITP+→s-LNv_a` and one `s-CPDN3D→CB1449`, all composed through male-CNS. Nothing curated is
lost — all 223 survive, **0 demotions**, 2 best-tier promotions; 33 neurons' verdict *sets* change only
because they gain rival rows. The `banc_v626`-composed pair `s-CPDN3D→CB3767` (1-to-N, 6 sources) is
**6/6 unmatched**: that connector bought rows and no evidence. `in_branch_pool` 198→205 reproduces the
205 `AGENTS.md` §2 carries as BANC's full-map claim count, so the second producer agrees on that basis
too — but a pool is not a claim (§9).

## Reading 3 — the scope question, male-CNS (cells 2 vs 4), and the answer is *negative*

43 → **51 pairs**; the 8 additions are `composed` via {`hemibrain:v1.2.1` ×3, `banc_v626` ×3,
`banc_v888` ×2}. `in_branch_pool` **204 → 230** — the full-map claim count §2 predicts — but:

| | curated | full |
| --- | --- | --- |
| rows / distinct src adjudicated | 223 / 212 | 250 / **211** |
| verdicts | vs **51** · v 140 · b 26 · u 6 | vs **40** · v 136 · b 27 · u **47** |
| verified-tier rows | **191** | **176 (−15)** |
| source `assigned` / `unpaired_unproposed` | 115 / 64 | **108 / 77** |
| `reached_as_candidates_only` / `holes` | 27 / **5** | 56 / **0** |

The 31 rows on the composed pairs are **28 `unmatched` + 3 `borderline`, 0 verified-tier**, and 26 of
the 29 neurons they touch were already adjudicated under curated. **Zero** source neurons reach a
verified tier only because of a composed route. Best-tier **promotions 0, demotions 10**, and **14
source neurons leave adjudication entirely** (11 verified, 2 verified_strong, 1 borderline; 10 of them
`s-CPDN3B`, 4 `s-CPDN3C`) while 13 others enter.

**The mechanism is the route graph, not the scoring — scope is not additive.** `pairs only in curated:
none`: every curated pair survives into full, still `direct`, still `pool_basis 'linker rows'`. What
changes is *who belongs to a pair*: `s-CPDN3B→CB1011` keeps `target_neurons 9` but its
**`source_neurons` fall 10 → 7**, and `s-CPDN3C`'s direct pairs *gain* target members
(`SMP220` 6→12, `SMP227` 3→6). For `s-CPDN3B`/`s-CPDN3C` the adjudicated rows barely move (41→40)
while verified-tier rows collapse 36→23 and `unmatched` appears 0→9. The 14 dropped neurons are still
in the run — they re-surface in `expansion/target_matches.csv` at `pool_category 'borderline'` and in
`expansion/out_map_expansion.csv` — so they were re-tiered, not skipped: e.g.
`720575940608288092` is `verified` on `s-CPDN3B→CB1011` in curated and has **no pair row at all** in
full. Pool sizes (`set_coverage.source.per_type`) are unchanged at 25/32, so the *pool* did not shrink;
the *pair definition* was re-derived from a wider linker set.

**Consequence for the article.** `full` is not `curated + more`: widening the route re-derives which
source neurons belong to which direct pair, and on male-CNS that costs 14 verified neurons and 15
verified-tier rows to buy 31 rows of which none is verified, while closing 5 target holes (`holes 5→0`)
and reaching `in_branch_pool 230`. **Both volumes keep the curated basis: BANC 198, male-CNS 204.** No
claim set, no plate, no deck page moves. The `holes 5→0` gain and the verified-tier cost are the two
numbers a future argument for full-map would have to pay for. That a scope-widening option can *reduce*
verified coverage is a DROCAT-side behaviour worth raising as its own commit discussion — it is not
fixed here (§1).

## Corroboration the queue produced for its own sake

`[mapper-gap] SMP217: 15 row(s) with NO backward mapping to the source dataset` in cell 1's
`user_warning_notes.txt` — TM VEV independently flags the population `user_data/banc_mapped_type_annotations.csv`
covers. The unit is **rows, not neurons**: the predicate is
`src/comparison/mapping_validation.py:4010-4017` (`category == 'candidates'` and the
`candidate_annotation()` token `{type}(no_source)` from `:1803`), and in cell 1 those rows are
examinees 12 + deep_candidates 2 + gap_fill_proposals 1 = **15 rows over 4 distinct neurons**
(`relatives.csv`'s 23 are `category == 'relative'` and correctly excluded). BANC's index types exactly
**6** neurons `SMP217`, all six are `16`'s `not_mapped` rows, so the warning names 4 of the 6 as
unroutable candidates and the other 2 are never reached even as candidates. Never quote "15" as neurons.
Cell 1 also flags `FLA101f_c` (1 row) and `(untyped)` 17 rows; cell 3 has the same SMP217/FLA101f_c
lines with `(untyped)` grown to 42; cell 4 flags 8 further male-CNS types (`CB4091` 5, `SMP410` 3,
`PRW008` 3, `SMP401` 2, and `SLP402_a`/`SMP319`/`SMP402`/`aMe6c` 1 each). Note cell 4's composed pair
`s-CPDN3A → SMP217` (`via banc_v626`, `evidence_only`): male-CNS's own `SMP217` becomes *transitively*
reachable, adjudicating 1 `unmatched` + 3 `borderline` — partial mapper evidence for the same cluster
name this article hand-annotated on the BANC side.

## Decisions

1. Published bases unchanged: BANC **198**, male-CNS **204**, both `curated`. `15`/`16`/`08`/`13`
   and deck pages 3–4 are untouched by this queue.
2. The 09-28 matrix is **not** superseded as a reference: its male-CNS cell reproduces exactly, and its
   BANC cell differs by 4 documented demotions attributable to `cb1221a`-era bar work. Today's grid is a
   *new reference for the scope question*, not a re-run that invalidates the old one.
3. Quotability: cell 4 is clean-tree (`2f3da73`, `git_dirty=False`) and quotable as the full-map male-CNS
   reading. Cells 1–3 are dirty; if a quotable curated pair is needed, re-run cells 1–2 on the next
   committed head — 4,650 s + 3,515 s, plus whatever `wait_quiet()` costs.

## Defects found in this repo's own tooling

- **`20_run_tmvev_grid2x2.sh` mis-names its first column.** Line 58 writes `date -Iseconds` at
  *completion* under the header `started`; the true start is only in the run folder's stamp and the
  runner's stdout. Not fixed mid-queue: editing a running bash script executes from a byte offset and
  can skip or corrupt code. Fix after the queue, and read the column as `finished`.
- **`06` cannot dock this grid safely.** Its cell key is `(direction, mode)` — `by_cell.setdefault()`
  in `analysis/06_tmvev_ingest.py`, with `mode_of_live()` reading only
  `parameters.json["validation_mode"]` and `archive_cell()` archiving whatever else holds that mode —
  so **`route_scope` is not part of the cell**. Measured with `06 --dry-run` on this queue: it prints
  `4 completed run(s) over 2 cell(s): FAFB-to-BANC/family, FAFB-to-MCNS/family` and selects only the
  newer `full` stamp per direction, i.e. it would silently discard both `curated` cells *and* archive
  the live 09-28 curated family runs as "the cells they replace". Task #13 is a measured blocker, not a
  convenience, and `06` is held dirty by a sibling session (their 48+/56− hunks restate the
  one-run-per-`(direction, mode)` rule, so the scope is not in them).
  **Do not run `06` on `local_data/tmvev-grid2x2-20261003` until #13 lands.** The grid was homed
  instead, outside `TM VEV/`: `data/raw/type_mapping/full-map TM VEV/`, cells labelled
  `<mode>_<scope>_<stamp>`, cores digest-copied and scenes relocated by `11` (84 folders, 2.2 GiB,
  84/84 report links resolving both ways). Full account: `records/2026-10-03_tmvev-grid2x2-staged/`.
- **Plan gate 2 was unsatisfiable as written** and is replaced (commit `fb53952`): `parameters.json`
  carries 54 keys in these cells and the identical key set to the 09-28 twins, no `route`/`scope` key,
  no file in a run folder mentions `route_scope`, and the log never echoes the flag. The discriminator
  is `mapping_export.csv → route_basis` / `via_mid`, corroborated by the launch record's `scope`
  column — which is exactly the authority `06` must read once #13 lands.

## Next steps

1. #13: give `06` a scope-aware cell key (in DROCAT-independent project code, its own commit, once the
   sibling's hunks in `analysis/06_tmvev_ingest.py` land), then `06 → 11` per cell and gate 3 on the
   relocated scenes.
2. #15 reads: the four cells' `report.html` through `11`'s symlink, then the scope/bug-fix tables above
   promoted into `ARTIFACT_INDEX.md` §2.2 with their basis per cell.
3. Optional: a clean-head re-run of cells 1–2, and the cost question on BANC's 5e collapse —
   measured against cache state, not asserted.

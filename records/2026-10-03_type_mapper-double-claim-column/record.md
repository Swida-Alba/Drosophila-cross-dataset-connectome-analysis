# `fafb_mapped_type` widened to the type mapper's own answer (the double claim was invisible)

**Date** 2026-10-03 · **Scripts** `analysis/15_mapped_clock_type_tables.py`,
`analysis/16_native_and_mapper_tables.py`, `analysis/17_smp227_connectivity_check.py`,
`analysis/18_smp227_morphology_check.py`, then the re-run chain `15 → 16 → 23 → 25 → 26 → 27`
**Asked for:** "the SMP227 has 3 neurons mapped to both s-CPDN3C and D, the fafb mapped type should be
the two types separated by ';' to match the type mapper behavior … the same issue exists for
`5thsLNv_LNd6` … inspect the source file generation, annotation, evidences cited, then update them."

**Result: the user was right on both counts, and the cause was two columns deep in the chain.**
`fafb_mapped_type` printed `03`'s *resolution* of a double claim instead of the mapper's answer, so
nothing downstream could tell that the mapper had hesitated. Seven male-CNS cells were affected; the
claim counts did not move.

## What the mapper actually says, in `01`'s own columns

Each pair row carries two target-id columns: `target_body_ids` (the **selected** bridge's pool) and
`all_valid_target_body_ids` (the union over **every** supported bridge). The three SMP227 neurons and
the four `5thsLNv_LNd6` neurons sit in the all-valid union of two FAFB clock types each:

| pair | selected pool | all-valid targets | out of map |
| --- | --- | --- | --- |
| `s-CPDN3B → SMP227` | 6 ids | `84060, 100133, 105297` | 42274, 94735, 105297, 124307 |
| `s-CPDN3C → SMP227` | the same 6 | **`42274, 94735, 124307`** | 84060, 100133, 105297 |
| `s-CPDN3D → SMP227` | the same 6 | **`42274, 94735, 124307`** | 84060, 100133, 105297 |
| `5th-LNv → 5thsLNv_LNd6` | `11901, 12254, 13531, 14633` | all four | — |
| `LNd_CRY+_ITP+ → 5thsLNv_LNd6` | the same four | all four | — |

So `42274`/`94735`/`124307` are valid targets of C **and** D — the user's "both s-CPDN3C and D" read
off the report — and all four `5thsLNv_LNd6` neurons are valid targets of `5th-LNv` **and**
`LNd_CRY+_ITP+`. Which column the answer lives in matters: on the *selected* pool every one of the six
SMP227 neurons would belong to all three types (B, C and D pools are the same six ids), which is why
`16`'s pool-derived `mapper_ambiguous_neurons` counted **10** while the real double-claim count is
**7** — 84060, 100133 and 105297 are mentioned by rival pools but validly mapped by one type only.
Rival pools are not rival answers; this is §9's distinction seen from the other side.

## Where the answer was lost, in order

1. **`03_clock_profile_groups.py:apply_curated_override()`** — the intended collapse. Its own docstring
   says it "moves hand-assigned male-CNS neurons out of the mapper's double-claim" for "the seven male-CNS
   neurons the mapper claimed for two source types each". It `discard`s each of the seven from every
   group and re-adds it to the assigned one, "so the MCNS rows become a partition" — which is what the
   plate (`04`/`05`) needs to draw one neuron in one row. **This is right, and it was not changed**: the
   claim basis stays 204 and the groups stay disjoint.
2. **`15_mapped_clock_type_tables.py`** — carried only the selected pool and the post-override
   `claimed_body_ids`. The all-valid column never came across, so from `15` down the double claim was
   unrecoverable. `s-CPDN3C → SMP227` printed `claimed_neurons: 0`, which is true of the adoption and
   says nothing about the mapping.
3. **`16_native_and_mapper_tables.py`** — `fafb_mapped_type` was `by_type` (who adopted it) for claimed
   rows and `pooled_map`/`evidence_map` (whose pool mentions it) otherwise. And its gate enforced the
   collapse: *"03 applied the assignment, so a claimed row's annotation and its mapped type are the same
   fact and must read the same."* A single-type cell was therefore required by construction.

## What changed

| script | change |
| --- | --- |
| `15` | two new columns per pair, `valid_target_neurons` / `valid_target_body_ids`, copied from `01`'s `all_valid_target_body_ids`; new census `double_claimed_neurons`, `double_claimed_detail`, `all_valid_outside_selected_pool`; and a **refusal** — male-CNS's set of neurons validly mapped by two FAFB types must equal `03`'s curated-override roster exactly, so the two scripts cannot drift apart |
| `16` | `fafb_mapped_type` = the claim/pool types it already had **∪** that pair-level all-valid set; the equality gate becomes membership (a claimed row's annotation must be one of the types named), plus three new refusals: a claimed row naming two types with no `custom_annotation`; a `not_mapped` row that names any type; a neuron validly mapped that no pool mentions (which would fall out of the universe) |
| `17`, `18` | the readers. Both had `claims.get(b) == t`, so the moment `16`'s cell named two types it matched **no** side. The other naive reading — membership over the cell — is worse: the four double-named neurons sit on the C **and** D sides at once, so `vs_C` and `vs_D` are means over the same members, every `side` flips D→C, and the contrast compares a group with itself. Both fail silently. They now take their sides from a `claim_partition()` helper reading `15`'s `claimed_body_ids` (a partition by construction, and it refuses if it ever is not), and report `16`'s cell beside it as `named_by_mapper` / `reached_by_fafb`. **Rebuilt from the stored 10-02 run folders, all three tables the readers write are byte-identical to the published ones** (recipe below). The split is reproduced exactly: B ← 84060, 100133; D ← 42274, 94735, 124307; C ← none — and `17.claim_partition == 18.claim_partition` |
| `23`, `26`, `27`, `25` | not edited, only re-run: each rebuilds or digests what `15`/`16` now say |

The widened cells, all seven claimed plus `105297` which already read multi-valued:

| bodyId | male-CNS type | before | now | `custom_annotation` |
| --- | --- | --- | --- | --- |
| 13531, 12254 | `5thsLNv_LNd6` | `5th-LNv` | `5th-LNv;LNd_CRY+_ITP+` | `5th-LNv` |
| 11901, 14633 | `5thsLNv_LNd6` | `LNd_CRY+_ITP+` | `5th-LNv;LNd_CRY+_ITP+` | `LNd_CRY+_ITP+` |
| 42274, 94735, 124307 | `SMP227` | `s-CPDN3D` | `s-CPDN3C;s-CPDN3D` | `s-CPDN3D` |
| 105297 | `SMP227` (pooled) | `s-CPDN3B;s-CPDN3C;s-CPDN3D` | unchanged | `s-CPDN3B` |

Order inside a cell is `sorted()`, so `5th-LNv` precedes `LNd_CRY+_ITP+` and `s-CPDN3C` precedes
`s-CPDN3D`; the join is `;` with no space, the mapper's own convention.

## The readers were checked by rebuilding their tables, not by reading the diff

`17`/`18` need a DROCAT board to *run*, but their tables are pure functions of a stored run folder
plus the two committed tables, so the fix is checkable here. Recipe (re-runnable, no DROCAT call):
load both modules with `importlib`; take the partition from `17.groups(5)` / `18.population()`; rebuild
`17.sibling_block(run_dir, probe_ids, claims)` over
`data/raw/profiling/profiling_MCNS_ref_s-CPDN3B_etc_20261002_211539` and
`17.homolog_lines(probe_ids, claims)` over `be.RAW/homologs/homologs_MCNS_to_FAFB_…_20260926_184810`;
rebuild `18.sibling_means` by melting the stored
`data/raw/morphology/mcns-{vector_v2,nblast}-morph1/bodyid_level/bodyid_similarity_*.csv` — exactly
what `frame_a` returns — and `pandas.DataFrame.equals` against the record CSVs after `fillna("")`
(a NaN and a blank must not read as a difference). Measured:

| table | rebuilt | published | identical |
| --- | --- | --- | --- |
| `records/…-connectivity-smp227_4/smp227_siblings.csv` | (15, 26) | (15, 26) | **True** |
| `records/…-connectivity-smp227_4/smp227_fafb_homologs.csv` | (6, 23) | (6, 23) | **True** |
| `records/…-morphology-morph1/morph_siblings.csv` | (12, 7) | (12, 7) | **True** |

Both rejected readings were also measured, because "the fix preserves the output" is only worth
something if the obvious alternative does not: feeding `sibling_block`/`homolog_lines` the whole
`16` cell as one value leaves sides B 2 / C 0 / D 0 and turns `correct_by_max` into 4 `no` + 2 `yes`
where the published table is 4 `yes` / 1 `no` / 1 blank; feeding it the cell as a *set* gives sides
B 3 / C 4 / D 4 (the C and D sides share all four of 42274, 94735, 124307, 105297), flips every
probe's `side` from D to C, and prints 5 `yes` / 1 `no`. Neither raises.

What *does* change on a future run is the reporting column only: `18`'s `named_by_mapper` and `17`'s
`reached_by_fafb` will print `s-CPDN3C;s-CPDN3D` for the three settled neurons, where `18`'s 10-02
manifest recorded the single `s-CPDN3D`. That is the point of the widening, and it is why the tables
above were compared column-by-column rather than by a printed count. The three shapes, the reproduced
sides and both rejected readings are also written into this folder's `digest_gate.json` under
`readers_byte_identity`, so the claim has a machine-readable witness beside the prose.

## The annotation and the evidence it cites (asked for explicitly)

The letters in `custom_annotation` are **not** from these two tables — `16` reads them from
`user_data/mcns_double_claimed_assignments.csv` (7 rows) and `user_data/mcns_mapped_type_annotations.csv`
(105297 and the rest), and it refuses an annotation that is not one of the types the mapper named. The
user's recollection that the annotation "already read the homolog evidence" is right and checkable:

- `42274`/`94735`/`124307` → `evidence_kind = best_match`, `evidence_run =
  homologs_MCNS_to_FAFB_100133_105297_124307_94735_84060_42274_20260926_184810`, with the bodyId-level
  jaccard quoted in the row's note (0.2708 / 0.2826 / 0.3571). `03.verify_best_match()` re-reads that
  run's `by_type/<id>/results/homolog_results.csv` and **refuses** if the assigned type is not the top
  match; `03`'s manifest carries the scores it checked (`assignment_override.best_match.<id>`).
- The four `5thsLNv_LNd6` → `evidence_kind = pairing`, `evidence_run =
  profiling_MCNS_5thsLNv_LNd6_20260924_170711`. `03.score_assignment_from_evidence()` enumerates all
  three 2+2 partitions of the four neurons and the curated one wins on jaccard, weighted jaccard and
  cosine (1.3867 / 1.4436 / 1.9202 against 1.3205–1.8878), `curated_is_best: true` on each.
- Both notes say *"mapper double-claimed this neuron for X and Y"* — the file already recorded the
  conflict that the table could not show. The evidence files are tracked, the runs behind them
  force-added (7.2 MB and 94 MB on disk, results core in git), per §3.

So the annotation was sound and its citations hold; only the display of the mapper's answer was wrong.
Nothing in `user_data/` needed editing, and the claim sets did not move.

## Digest gate

| file | before | after | |
| --- | --- | --- | --- |
| `data/clock_mapped/fafb_clock_to_mcns_v1_0.csv` | `1d3af4e5626fcd23…` | `4e5b85fa0818828c…` | 43 pairs, 204 claimed, 219 pool — unchanged |
| `data/clock_mapped/fafb_clock_to_banc_v888.csv` | `576669876433cbed…` | `ecc8d0b8da9f9741…` | 42 pairs, 198 / 207 — unchanged |
| `data/clock_native_and_mapper/MCNS_native_and_mapper.csv` | `216881977a77a946…` | `fc11f0450eb45bd5…` | 219 rows, tiers unchanged |
| `data/clock_native_and_mapper/BANC_native_and_mapper.csv` | `80dabfb42397ffd0…` | **identical** | no BANC neuron is double-mapped |
| `…/FAFB-to-MCNS/MCNS_clock_route_population_245.csv` | `ec059cbbc2dbc667…` | `a3b61cc6f9686b22…` | 245 rows, 204/15/26 |
| `data/clock_validated_expanded/MCNS_validated_245.csv` | `99a9acb98af7d6f0…` | `bf85b7a9270928a6…` | 245 × 8; the 26 letters unchanged |
| `data/clock_validated_expanded/BANC_validated_196.csv` | `a536759dae46a2c9…` | **identical** | 196 rows, 181 claims |
| `…/CB4091_SMP217_map_back_FAFB/CB4091_SMP217_to_FAFB_sCPDN3_mapping.csv` | `18feda82eb2d44df…` | **identical** | the 26 allocations did not move |

Three of the four published claim-relevant counts are the arithmetic this must not disturb —
198 / 204 claims, 207 / 219 pool, 245 route population — and all three held. BANC's byte-identity is
the shape of the fix, not an accident: BANC has no neuron validly mapped by two FAFB clock types
(`double_claimed_neurons: 0`), so widening had nothing to say there. Deck pages 3–6 draw on `16`'s
tiers and `03`'s groups, neither of which moved, so **no re-render was needed**; `21`'s page-5/6
digest re-checks still pass against the same BANC file.

## Gates, demonstrated on seeded defects

Same protocol as `26`/`27`: an isolated tree (`/tmp/probe1516`, real inputs copied, each case
restored afterwards), every mutation run against the script, the restored baseline passing after each
batch. Seven refusals observed, all for the right reason:

| seeded defect | what it said |
| --- | --- |
| `15`: `03`'s roster missing `42274` | "the all-valid double claims are […7 ids], but 03's curated override settled […6] — the table and the claim manifest no longer describe the same mapping" |
| `15`: `s-CPDN3C → SMP227`'s all-valid list emptied | same gate, difference `['124307', '42274', '94735']` — it catches the mapper losing a double claim too |
| `16`: a curated pick of `LPN` on a C-or-D neuron | "custom_annotation 'LPN' is not one of the claimed FAFB types ['s-CPDN3C','s-CPDN3D']" (and the pre-existing pool gate fired alongside) |
| `16`: `42274` deleted from the assignment file | "1 claimed row(s) name more than one FAFB clock type and carry no custom_annotation ([('42274','s-CPDN3C;s-CPDN3D')])" |
| `16`: the same, on the BANC side | identical refusal for `720575941429346185` after `s-CPDN3C` was made to name it — the gate is not male-CNS-specific |
| `16`: a valid id in no pool and no native row | "1 neurons are in a pair's all-valid target union but in no pool and in no native row" |
| `16`: BANC's `SMP217` (a `not_mapped` row) named by `s-CPDN3C` | "1 not_mapped rows name a FAFB clock type … the tiers and the type column disagree about who mapped it" |

Two probes were wrong before they were right, and that is worth recording: the first draft of the
"unsettled double claim" gate sat **inside the loop over annotated rows**, so a row *missing* its
annotation was invisible to it — the defect passed. Moved to a scan over multi-valued claimed rows
it fires as intended. And the first BANC mutation was a no-op (it widened a row that already named
`s-CPDN3D`, so no second type appeared); re-seeded against a different pair it refused. A gate that
passes on the first try is not yet a gate.

## Grading

`27`/`26`/`25`/`23`/`16`/`15` re-ran on DROCAT `8116216cefe8`, `drocat_dirty: true`, but none of them
imports a DROCAT module — they read committed CSVs, two parquet neuron indexes and the ingested run's
export, so the flag does not reach these numbers (the same argument `16`'s 10-02 and 10-03 records
make). `03` was **not** re-run: its claim sets are the adoption record and nothing here re-decided an
adoption. `17`/`18` were not re-run either — their instruments need a DROCAT board — so the sibling
and homolog tables in their records stay as the 10-02 runs wrote them, with the reader fixed for the
next run; the check that the fix prints the same tables is the rebuilt-CSV comparison above, exactly
zero differences on all three.

## Next

1. `03` could publish `mapper_double_claimed: {bodyId: [types]}` so the conflict is recoverable from
   the claim manifest alone, not only from `15`'s new columns. Not done here: it means re-running
   `03` on a clean head, which is the same event that makes the whole chain quotable.
2. If a figure wants to show the mapper hesitating, the cell now says so; if it wants the settled
   letter, it should read `custom_annotation` (or `03`'s group), never the first token of a `;` cell.
   That is now a caption rule, not a guess.
3. `16`'s `mapper_ambiguous_neurons` still counts pool mentions (10 male-CNS). If a reader needs
   "how many did the mapper genuinely hesitate over", the number is `double_claimed_neurons` (7).

# The 245-neuron male-CNS clock route population, one row per neuron

**Date** 2026-10-03 · **Script** `analysis/23_mcns_clock_route_population_245.py --stamp 20261003_245`
**Datasets** population volume `male-cns:v1.0`; source `flywire_FAFB_v783`; mode `exact`
**Output** `data/type_mapping/FAFB-to-MCNS/MCNS_clock_route_population_245.csv`

## Question

`ARTIFACT_INDEX.md` §2 publishes **245** as the male-CNS route population — 204 claim + 15
pool-only + `CB4091` (20) + `SMP217` (6) — and the MCNS→FAFB `family` cell of 2026-09-29 was run
against exactly its 42 MCNS types. Can that 245 be written out the way `16` writes the 219, so the
26 neurons the mapping does not reach sit in the same table as the ones it does, with their tier
named rather than implied?

Requested location: the `FAFB-to-MCNS/TM VEV/` folder, i.e. beside the run that excluded them.
Requested format: `data/clock_native_and_mapper/MCNS_native_and_mapper.csv`.

## The table

245 rows, `16`'s 8 columns verbatim (`bodyId, type, instance, fafb_clock_type, is_native,
mapper_status, fafb_mapped_type, custom_annotation`), 11,625 bytes, sha-256
`a3b61cc6f9686b22eabcd0b3ac576ba5925c6644984ff8e37e2412073cf77575`
(the reference table it embeds is `fc11f0450eb45bd5…`, 219 rows).

| `mapper_status` | neurons | what it means here |
| --- | --- | --- |
| `claimed` | **204** | `16`'s tier, unchanged — `03`'s claim set, the only basis §9 allows behind "the mapping maps something" |
| `pooled` | **15** | `16`'s tier, unchanged — in an adopted pair's pool, not claimed |
| `route_added` | **26** | **new tier**: in the route population by the curator's decision (`12.ADDED_TYPES`), not by the mapping |

`evidence_reached` and `not_mapped` are 0 for male-CNS, as in `16`, so `claimed + pooled +
evidence_reached + not_mapped = 219` still holds *inside* this table and `route_added` is exactly
the delta to 245. Other census: 42 distinct MCNS types (= the cell's `query_types`), 52
`is_native == true` (= `13`'s set M, all of it claimed), 0 duplicate bodyIds, 0 rows without their
own `type`.

The 26: `CB4091` 20 (`18681 CB4091_L`, …) and `SMP217` 6 (`32796`, `39416`, `55787`, `99524`, …) —
per-id lists in `route_population_manifest.json → added_body_ids`. They sort last because
`fafb_mapped_type` is empty for every one of them.

## Why `route_added` is not `pooled`, measured three ways

1. **No pool mentions them.** Union of `claimed_body_ids` and `pool_target_body_ids` over all
   **43** pairs in `15`'s male-CNS table: 0 of the 26 appear. The tier cannot be a mapper tier.
   **Refined the same day by `24`**, which read the **FAFB→MCNS** `family` cells at bodyId level
   (source `flywire_FAFB_v783` query `circadian_clock`, target `male-cns:v1.0`): `route_added`
   means *unclaimed by an adopted flow*, not *unseen by the validator*. Those cells'
   `expansion/target_matches.csv` carries a row for every one of the 26 with a FAFB
   `primary_source_type`, `gap_fill_dedup` splits them **candidates 9 / relatives 17**, and
   `relatives.csv` names the branches that pulled them in (`s-CPDN3B→CB3252`, `s-CPDN3D→CB3508`,
   `s-CPDN3D→SMP223` for CB4091; `s-CPDN3A→SMP216` for SMP217). That is exactly how they entered
   the population, and it is the claim level that differs — a type-pair pool, not a bodyId scan.
   The allocation this feeds is in `records/2026-10-03_type_mapper-route-added-cpdn3-allocation/`.
2. **The run dropped them by key, not by wording.** `set_coverage.json → source.per_type` of the
   MCNS→FAFB cell carries **40** of its 42 `query_types` as keys; the 2 names missing are exactly
   `CB4091` and `SMP217`. That set-difference is the gate. The cell's `README.txt` prose —
   `CB4091 → CB4091: empty target pool — excluded` (line 36) and the same for `SMP217` (line 53) —
   is only *corroborated* (`readme_excluded_lines_agree: true`), because a reworded sentence must
   not move a contract (`AGENTS.md` §7 register; `feedback-structural-contracts-not-prose`).
3. **The two types have no FAFB home to be pooled into.** `CB4091 → flywire_FAFB_v783` returns 0
   flows (`records/2026-09-28_type_mapper-cb4091-homolog-scene/`), and BANC's own six `SMP217`
   neurons are the six `not_mapped` rows `16`'s second pass annotated by hand — the same *cluster
   name* in a different volume, which is why the export also checks that no male-CNS id in the 26
   collides with `user_data/banc_mapped_type_annotations.csv` (measured: 0).

## The closure gate — why the number is 245 and not merely a sum

`parameters.json → query_types` (42 names, from the newest cell matching source
`male-cns:v1.0` → target `flywire_FAFB_v783`, discovered over a `*/TM VEV/` glob) is closed over the
volume's index: `closure(42 types) = 245` distinct bodyIds, `219 ∪ the 26 = 245`, **0 in either
difference**, and `closure − 219` has type census exactly `{CB4091: 20, SMP217: 6}`. Two guards
around it: no query type appears inside a comma-joined compound `type` in the index (781 compound
rows scanned, 0 hits — an exact match would otherwise silently drop them), and `per_type` names
nothing outside `query_types`.

**Corroboration independent of the run.** The plan's own recipe (§0 of
`_plan/plan-mcns-clock-route-to-banc.md`) builds 245 from the 2026-09-28 mapper export's
`target_body_ids` union plus the two index types, on a different basis path than `15 → 16`. Run
here against the committed 09-28 export: `219 + 26 = 245`, **identical as a set of ids** to this
table (symmetric difference 0). The population therefore does not rest on the dirty cell.

## Provenance and grading

`provenance.json` says `drocat_sha c50233e`, **`drocat_dirty: true`** — a sibling session's live
worktree. **That flag does not reach this artifact**: `23` imports no DROCAT module
(`grep -c "use_drocat|from comparison|import ui|from ui"` on the script = **0**), exactly as `16`'s
second pass argued. What it does read from the run folder is `parameters.json` and `set_coverage.json`
— the cell's *inputs and key sets*, never its verdicts — and that cell's own fingerprint is
`7e51c97` **dirty** (§8). So: the 245 is quotable as a **population** (independently reproduced from
the 09-28 export above), and nothing in this table is a TM VEV **verdict**.

## One deviation, stated — and corrected the same day

- **A derived table was written into `data/raw/`.** §3 defines `data/raw/` as DROCAT's own exports;
  this file is derived by `23` from committed tables plus one index. It was put there because the
  request named that folder, and the TM VEV `README.md` gained a 4th-shape entry to say what it was.
  The second pass below moved it to `data/type_mapping/FAFB-to-MCNS/` — the **direction root**, one
  level up — because it is not validation output and the direction is what it actually describes.
  The shape entry became a "not here, but of this direction" pointer, so the TM VEV folder still
  enumerates exactly the three shapes `06`/`11` do not glob.
- `23` calls `be.archive_superseded()` before writing, so a re-run moves the previous CSV to
  `archive/<date>_superseded/<HHMMSS>/…` rather than overwriting it (first write: `superseded_to:
  null`).

## Tooling check

`analysis/11_relocate_tmvev_scenes.py --dry-run` after the write: **13 run folders inspected**,
each `already relocated (21 folders, 0 dead links)` (40 for the MCNS→FAFB one) — a top-level `.csv`
matches neither `06`'s `type-map-validation_*` glob nor `11`'s, so the 21-scenes-per-run invariant
this folder is built around is untouched. Measured rather than reasoned, per the §-register entry on
discovery globs.

---

# Second pass the same day: the tree move, the new home, and a re-baseline that moved nothing

Three more things happened to this file after the pass above, none of which changed a row.

## 1. `data/raw/type_mapping/` became `data/type_mapping/`

The whole direction tree was `git mv`'d one level up (250 tracked files, 7.6 GB, one rename per
file), the path now resolves in `drocat_backend.TYPE_MAPPING`, and 148 path tokens + 11
`be.RAW / "type_mapping"` forms were rewritten across 54 files. Account:
`records/2026-10-03_type-mapping-tree-relocated/`. `23`'s `CELL_GLOB` walk is direction-agnostic by
`*/TM VEV/`, so it found the MCNS→FAFB cell unchanged — printed discovery set: **9 folders scanned,
1 matching** `male-cns:v1.0 → flywire_FAFB_v783`.

## 2. The CSV moved to the direction root

Old location superseded into `archive/2026-10-03_superseded/192106/data/type_mapping/FAFB-to-MCNS/TM
VEV/MCNS_clock_route_population_245.csv`; written fresh at
`data/type_mapping/FAFB-to-MCNS/MCNS_clock_route_population_245.csv`. **Same SHA-256**
(`a3b61cc6f9686b22eabcd0b3ac576ba5925c6644984ff8e37e2412073cf77575`, 11,625 bytes, 245 rows) — the
move changed the file's address, not its content. That also retired the `.gitignore` gap the first
pass exposed: an archived data file lands at `archive/<date>/…/data/…`, which the existing
`archive/**/data_raw/` rule did not cover, so `archive/**/data/` was added and
`git check-ignore -v` now matches it.

## 3. The re-baseline chain re-ran through it

`01 --scope curated` on DROCAT `c50233e` → `03` → `15` (re-pinned to
`…_curated_20261003_192339.csv`) → `16` → `23`. The new curated export is **byte-identical** to the
10-02 generation, `16`'s `MCNS_native_and_mapper.csv` hashed the same (`fc11f0450eb45bd5…`), and this
table re-derived the same 245 rows: `claimed 204 · pooled 15 · route_added 26`, 42 types, 52
`is_native`, 0 duplicate ids, `route_added` still mentioned by **0** of 43 pairs' pool columns.
`23`'s row-for-row equality gate against `16`'s committed file is what makes that chain a proof
rather than an assertion — if the mapping had moved, the export would have refused to write.
Records: `2026-10-03_type_mapper-baseline-20261003_192339/`, `2026-10-03_mapped-clock-type-tables/`,
`2026-10-03_native-and-mapper-clock-tables/`.


## Not changed

No claim set moved: BANC stays **198**, male-CNS **204** (§9). `16`'s table is untouched and is
re-read as the drift check — `23` refuses to write unless its freshly built 219 equal the committed
CSV row for row (they did). Deck pages, plates, and `15`'s pair tables: untouched.

## Next

1. §3's force-add exception is a judgement call left open: the CSV is 11.6 KB and git-ignored under
   `data/`, while the manifest beside it (in this record) is the versioned copy of the same roster
   with per-id lists and the hash. Force-add the CSV only if a published sentence comes to rest on
   the file itself, as `10`'s `banc_only_clock_neurons.csv` did.
2. `_plan/plan-mcns-clock-route-to-banc.md` — the source §2 cites for 245 — lives in DROCAT's
   ignored `_plan/`, not in this repo's `_plan/` where project memory says plans belong. Its §0
   recipe is reproduced in full above, so the number survives the file being cleared.
3. If `CB4091`/`SMP217` ever need a FAFB type, the route is the mapper or a curated assignment with
   evidence (`12`'s composition lane named male-CNS `SMP228` for one BANC SMP217 neuron — nothing
   equivalent exists for the male-CNS 26), not a TM VEV re-run: the instrument excludes these types
   by construction.

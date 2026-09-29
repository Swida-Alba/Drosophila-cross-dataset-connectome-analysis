# 2026-09-29 — docking the MCNS→FAFB `family` cell: what the 245 route neurons say back about FAFB

**Asked for:** use the 245 mapped MCNS clock neurons to map back to FAFB in TM VEV's `family` mode.

**Queue:** `local_data/tmvev-mcns-fafb-20260929/` — 1 cell, exit 0, **6,659 s** wall (1 h 51 m).
**Docked at:** `data/raw/type_mapping/MCNS-to-FAFB/TM VEV/type-map-validation_MCNS_to_FAFB_family_20260929_144603/`
— 28 core files / 3.5 MB by `06`, plus **40 scene folders / 0.59 GiB** by `11` (git-ignored, symlink
left at the queue path). `scripts/verify_tmvev_run_exports.py` on the queue: **0 FAIL**, and
`[self-check] 40/40 scene self-checks passed`.

**Provenance:** the run's own `input_fingerprint` is **`7e51c97` dirty** ⇒ §5 grades it *working,
not quotable*. The dirty set was verified at launch to be 5 UI files
(`ui/app.py`, `ui/components/common.py`, `ui/components/neuron_index_viewer.py`,
`ui/tabs/inter_dataset.py`, one UI test) and **none of them is on the TM VEV import path** —
measured by importing the full set and checking `sys.modules`, not by reading the diff: only
`ui.config` loads, and it is clean. §5 does not grade *which* files are dirty, so the caveat stands
either way; a quotable figure needs a re-run on a clean head.

## The query, and why it is 42 types rather than 245 ids

`RunMappingValidation.py` takes `--types`, never a bodyId list (`:73` required, no id option). The
245-neuron route population happens to be **exactly the closure of its 42 MCNS types** — re-checked
before launching: `closure(42 types) == pop`, 0 in each difference — so `--types` addresses this
population precisely. That is the only reason this instrument was usable here at all.

## What the run says

| Basis | Number |
| --- | --- |
| pairs resolved / claimed | 43 (38 `mapped`, 5 `valid_split_evidence`), all `tier=claim` |
| relationships | N-to-1 29 · 1-to-1 9 · 1-to-N 5 |
| verdict rows | 211 — `verified_strong` **52** · `verified` **136** · `borderline` 21 · `unmatched` 2 |
| `best` (mutual-best pairs) | 110 |
| distinct MCNS sources with a verdict | 204 |
| **distinct FAFB targets reached** | **107 — all 107 inside the 242-neuron §0 clock population** |
| …at the verified tier | 101 of 242 (**42%**) |
| FAFB types reached | **21 — the whole clock type set** (s-CPDN3A 27, s-CPDN3D 23, s-CPDN3B 19, s-CPDN3E 18, s-CPDN3C 16, APDN3 12, …) |
| target coverage | `mapped_target_set` 242 · `in_branch_pool` **212** · **holes 19** · reached-as-candidates-only 32 |
| source coverage | `total_queried` **219** · assigned 108 · fill-proposed-only 63 · unpaired-unproposed 48 |
| source status | verified 160 · borderline 27 · matched 17 |
| expansion | `relatives.csv` 422 rows (all `relative`) |
| gap fill | dedup 676 rows · levels: advice 413 · medium 27 · type-gated 19 · low 5 · **high 0** |
| morphology | gate **INACTIVE** — AUC 0.482 < 0.65 floor; 1,799/1,799 pairs scored; Track-A null bar p95 0.115 (n=1015) |
| run warnings | 273 × `skipped (no skeleton)` |

**The article-level reading.** The reverse route is **type-clean but neuron-partial**. It never
wanders outside the clock population — 107/107 targets are clock neurons across all 21 types —
which is the opposite of the MCNS→BANC hop, whose only route-only neurons were optic-lobe
look-alikes (and 3 of those are unproofread stubs: `_clock_production/records/2026-09-29_type_mapper-route-lookalike-scene/`).
But it recovers only 101 of the 242 at the assertable tier, and 19 clock neurons are reached by no
branch pool at all. So going out through male-CNS and back does not reconstruct the clock
population — it filters it, and the filter is the interesting object.

**Two traps this run sets for any citation:**

1. **One run, two source bases.** The scan adjudicated **204** (the claim set), while
   `set_coverage.source.total_queried` reports **219** (the type-pool basis). Neither is 245:
   `CB4091 → CB4091: empty target pool — excluded` and the same for `SMP217` at stage 1 removed 26
   neurons, and the 15 pool-only neurons are outside the claim basis by design. Naming the basis is
   not optional here — this is §9's claim-vs-pool rule inside a single artifact.
2. **`gap_fill_levels` has no `high` rows.** 413 of 464 graded fills are `advice`. A "the gap was
   filled" caption must not read the 676 dedup rows as accepted evidence.

## Cost: the scene stage is the whole bill, and it does not port across targets

Measured ladder (seconds): `1:resolve` 51 · `2:scans` 538 · `5:morphology` 394 ·
`3:categories` 5 · `5d:backward` 429 · `3b:coverage` 0 · `expansion:out-map` 31 ·
`5e:target matches` 835 · **`4:scenes` 4,367** · total 6,650.

**Scenes are 66% of the run at 105 s per parent**, not the ~20 s/parent measured on the MCNS-target
cells — my pre-launch ETA (15:45) was wrong by ~50 min for exactly this reason. Against FAFB's
137,871-target universe with 40 parents, one `family` cell costs **2.2× the 09-28 FAFB→MCNS family
cell (2,935 s)**. Quote a TM VEV ETA as `parents × per-parent scene cost for THAT target`, never as
a flat per-cell number.

## Three tooling breaks found while docking (all fixed here, none in DROCAT)

- **`06` assumed the source is always FAFB.** Its cell key and destination were
  `FAFB-to-{MCNS,BANC}` derived from the *target* alone, so a `male-cns → FAFB` run raised
  "target has no direction folder". Now keyed on `direction_of(params)` = `<SRC>-to-<TGT>` over a
  `SHORT_OF` map. Regression-checked: the 09-28 queue still resolves to the same 8
  `FAFB-to-*` cells.
- **`11` had the same assumption in its glob** — `FAFB-to-*/TM VEV/…` — so it reported
  "nothing to relocate — 8 runs, 0 dead links" while the new run's **40 scene links sat dead**.
  Now `*/TM VEV/…`. A per-target list is the wrong shape for a repo that has directions.
- **`11`'s note parser was bound to `06`'s wording.** It matched the literal sentence
  `Open them from …/visualization` while `06`'s note says `they are at …`, so the parser returned
  `None` and surfaced as `no scene dir at None`. **This break is ours, and it is committed:**
  `7535c2c` reworded `06`'s note and introduced `11`'s parser in the same commit, and the two
  phrases never agreed — the 09-28 runs only worked because their notes were written by the *older*
  `06`. The parser now takes the path itself, so prose can move again. Cross-script contracts must
  be matched on structure, not on a sentence.
- **One caveat on `06` in this working tree:** it also carries another session's uncommitted removal
  of the `store_drift` block (the per-volume "these cells ran on different stores" report), and that
  block read `w["short"]`. My rename to `w["direction"]` is only consistent while the block stays
  out — if it returns, it must key on `direction`, or `06` raises `KeyError` at the end of a
  successful ingest.

## Does the reverse route reach FAFB neurons outside the 242?

Measured per id-bearing column (source-side columns are male-CNS ids and were excluded by
classification, not by eye — a first pass that unioned every `*bodyId` column reported
"910 outside the 242", which was mostly the 204 MCNS sources):

**At every asserted tier, no.** `validation_results.target_bodyId` 107/107 inside,
`pool_categories.target_bodyId` 212/212, `source_candidates.target_bodyId` 58/58,
`family_candidates.ahead_target_bodyId` 29/29, and all `best_pool_target_bodyId` columns —
every claimed or pooled FAFB neuron is a clock neuron.

**Once candidates are included, extensively: 536 distinct non-clock FAFB neurons.** The run's
target-side universe is **778 ids = 242 in + 536 out**, and the outside set is the **visual
system**: `L1-3` 344, `R1-6` 29, `photo_receptor` cell_type 28, `PLP160` 10, `SMP523` 10, lamina
types — and **0 of the 536 carries any of the 21 clock type names**, so no clock type is being
reached outside the population.

| Column (target side) | ids | in 242 | outside |
| --- | --- | --- | --- |
| `expansion/target_matches.csv / target_bodyId` (stage 5e) | 778 | 242 | **536** |
| `gap_fill/gap_fill_dedup.csv / target_bodyId` | 676 | 242 | 434 |
| `expansion/relatives.csv / ahead_target_bodyId` | 415 | **0** | 415 |
| `expansion/backward_matches.csv / member_bodyId` | 162 | 32 | 130 |
| `validation/deep_candidates.csv / ahead_target_bodyId` | 190 | 84 | 106 |
| `expansion/out_map_expansion.csv / target_bodyId` | 57 | 21 | 36 |
| `validation/noise_filtered_candidates.csv / ahead_target_bodyId` | 50 | 24 | 26 |
| `validation/examinees.csv / ahead_target_bodyId` | 43 | 36 | 7 |
| `validation/forward_matches.csv / primary_target_bodyId` | 106 | 105 | **1** |

**The one exception is worth keeping.** `720575940620627836` = FAFB **`SMP538`** (`cell_type`
empty) is the *primary* forward match of MCNS source `22691` (`SMP539`): jaccard **0.1600** beat
the clock neuron `720575940631583519` (`DN1pD`) at **0.1569** — a 0.003 margin — with
`rank_union −0.71` and `primary_in_branch=False`. So the leak is not the claim machinery
over-reaching; it is a window ranking that preferred a same-neighbourhood non-clock type by three
thousandths. That is the shape of defect I-3 (the positional top-window cut) looks like from the
inside, and it is the reason the `ahead_target_bodyId` columns must never be captioned as
mapping results.

## Next steps

- Re-run on a clean DROCAT head if any of these numbers is going into the article (§5).
- The 26 excluded neurons (`CB4091` 20 + `SMP217` 6) need the mapper route, not TM VEV — and
  `CB4091` has no FAFB home at all (`CB4091 → flywire_FAFB_v783` returns 0 flows), so its exclusion
  is consistent with the hollow-home finding rather than a new one.
- `analysis/13` (instruments A+B of `_plan/plan-mcns-clock-route-to-banc.md`) still open; this run
  answers instrument C for the FAFB direction only, not the MCNS→BANC one.

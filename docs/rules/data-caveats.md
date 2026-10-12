# 9. Data caveats already paid for

Moved verbatim from `AGENTS.md` section "9. Data caveats already paid for" on 2026-10-11 so that `AGENTS.md`
stays under the project-doc byte budget (see `document-size-budget.md` here). Every line below is
unchanged from that section; only this header was added.

---

## 9. Data caveats already paid for

Measured against the caches on 2026-09-23; re-verify before quoting, since the
caches are rebuilt in place.

- **The BANC connectivity cache is ROI-pair granular, not neuron granular.**
  Whole-graph BANC statistics come from
  `datasets/banc_v888/banc_v888_synapse_table.parquet`; the cache is sound for
  per-neuron lookups only.
- **`cache/hemibrain_v1_2_1/connections.parquet` carried ~20.6k rows in another
  dataset's id space** — inert for id-keyed joins, corrupting for whole-table
  counts; its `cache_manifest.json` disagreed with the file too.
- **Read `validation/validation_results.csv` with `dtype={"source_bodyId": str,
  "target_bodyId": str}`.** Blank targets widen 18-digit FAFB ids to float64 and
  silently round them, emptying every join.
- **`matched` is a target-side pool `category`, not a source-side `verdict`**; the
  mutual-best pair count in `pair_summary.csv` is `best`. Never mix the two in a
  caption, and note that artifacts older than 2026-09-24 use the old naming.
- **Never state an enrichment factor without naming its null.** Uniform-random
  and degree-matched nulls differ by more than an order of magnitude on the
  clock subgraph (42× vs ~190× on hemibrain).
- **A bodyId count is meaningless without its basis.** One `circadian_clock`
  query yields 242 (the §0 population), 219/207 (union of the exported CSV's
  `*_body_ids` pool columns), 205/204 (pool union over the pair's flows, disclosure
  included) and **198/204 (the claim set — adopted flows only**, BANC/MCNS). Only
  the claim set may back an assertion that the mapping *maps* something; the pool
  figures answer "how many neurons do the involved types have". Source side has the
  same trap: MCNS claims 212 of the 242, so 30 clock neurons are out-map members of
  in-map types. `analysis/02_clock_claim_set_bodyids.py` is the recipe; DROCAT's
  own panel carries the same warning (in
  `ui/components/type_mapping_panel.py`, grep `205 vs 198` in its claim-vs-reach comment
  block — cited by string, not line: the panel has been refactored repeatedly and a line
  number here went stale within one day), which names that pair on this query.
- **A claim is not the mapper's whole answer.** `03` partitions a neuron that two FAFB clock types
  both validly map onto one of them (`apply_curated_override`, settled by
  `user_data/mcns_double_claimed_assignments.csv`), so the 198/204 claim sets are disjoint by
  construction — and a table built from the claims alone prints one type where the mapper named two.
  `15` therefore carries `valid_target_body_ids` beside `claimed_body_ids`, and `16`'s
  `fafb_mapped_type` is their union: 7 male-CNS neurons are named by two types (`42274`/`94735`/`124307`
  by `s-CPDN3C`**and**`s-CPDN3D`, the four `5thsLNv_LNd6` neurons by `5th-LNv`**and**`LNd_CRY+_ITP+`),
  0 in BANC. Say "the mapping claims N" only of the claim set; say "the mapper named two types for N
  neurons" only of the all-valid union, and read `custom_annotation` — not the first token of a `;`
  cell — for the settled letter, **and only when that value is a FAFB type name**: since 2026-10-05
  the column holds types only, because a *disposition* (`unmatched_fragments` / `unmatched_excluded` /
  `retyped_clock`, and the retired `unmatched_soma_location` — BANC's revalidation of a mapping) has
  its own tenth column, `match_annotation`. **One curator letter, four tokens:** the letter `x` splits
  on what the curator's second column says, and `16.token_for()` is the single place that decides — a
  type of §0 beside it makes the row `retyped_clock`, while a name tagged `(non-clock)` or no name at
  all makes it `unmatched_excluded`. Consumers must read `16.disposition_tokens()`, never
  `DISPOSITIONS.values()`: the latter is letter-keyed, so it omits `retyped_clock` and would count
  every corrected neuron as a rejection. The two acts are therefore separately readable, which is the
  point: **a token alone settles nothing** (`16.settled_type()` → blank, basis `curator_invalidated`,
  and `21` plates the neuron on `fafb_mapped_type`), while **a token beside a type is a correction** —
  the curator rejected the mapper's letter and verified one by eye — and settles on it with basis
  `human_retyped`, even though that type is not one whose pool reached the neuron. `27` removes the
  16 uncorrected rejections and keeps the 6 corrected ones; its 197-row table is a WORKSPACE
  intermediate (`data/type_mapping/FAFB-to-BANC/BANC_clock_revalidated_197.csv`; the copy
  published 2026-10-05 evening after the authorised re-pin is archived at
  `archive/2026-10-05_superseded-validated-197/`), and the published table is `35`'s
  `BANC_validated_198.csv` — the roster minus those removals plus the one verified addition,
  claims 182 (the frozen 18-coded/3-corrected morning cut of the same name is archived at
  `archive/2026-10-05_superseded-validated-198/`). The 4 neurons the curator verified as *non-clock*
  types are removals there, not retypes. A token left in
  `custom_annotation` raises, and `26`/`27` publish exactly the settled reading as a column,
  `settled_type`
  (the annotation, else the sole named type, else blank; the rule is `16.settled_type()`, imported by
  both so the two tables cannot drift), and measured on the published male-CNS table **5 of its 8
  multi-valued cells settle away from their own first token**. Note the third figure too: `16`'s `mapper_ambiguous_neurons` counts
  *pool mentions* (10 male-CNS), which is neither number; rival pools are not rival answers.
  A test that needs **disjoint** groups — `17`/`18`'s sibling contrast — must take its sides from
  `claimed_body_ids`, never from this union: measured on the stored run folders, reading the widened
  cell as one value empties the D side and turns 2 `yes` + 1 blank into `no` (4 `no` where the
  published table has 1), and reading it as a set puts the same
  four neurons on both sides so the comparison measures a group against itself. Neither raises.
- **Subgraph edge overlap cannot validate a mapping over a dense class** — on the
  clock sets, observed presence and the within-branch-pool null differed by less
  than two points.
- **Annotation depth nests, and it nests differently in each volume** (`29`). On BANC the name tier is
  a **strict subset of the Class tier** (`fine annotated − Class = 0`, 64 of 64), so the three
  annotation columns give a **two-step** ladder — 64 named / 98 Class-only / 51 that only
  `Sub Class == 'DN3'` reaches — and on male-CNS the chain is 52 named ⊂ 204 claimed ⊂ 219 with no
  residue at all, because its roster carries no `Class`/`Sub Class` column to residue against. So
  category counts at different levels **must not be summed or compared across volumes**: Class 162 +
  Sub Class 195 + fine annotated 64 is not 621 neurons, it is 213 counted three ways. Read the
  `combination` or `tier` block of `data/clock_native_and_mapper/<VOLUME>_annotation_breakdown.csv`
  for a disjoint number, and the `category` block only with its column test. Two more readings that
  look like one: the 143 BANC neurons with an accession id as their only `type` are named by the
  **mapping**, not by BANC (`fafb_mapped_type`, not an annotation), and the remaining 6 (`SMP217`)
  have a curator's assignment and no name from either source.
- **A tier is a partition only when the row says it is** (`31`).
  `data/clock_native_and_mapper/<VOLUME>_annotation_tiers.csv` carries two kinds of row: one naming
  a `group` (`admission`, `granularity`; male-CNS `tiers`) — those must sum to the population, be
  pairwise disjoint by bodyId and cover it, and the run refuses otherwise — and ungrouped counts
  (BANC's `t0` 162 / 133 / 27 / 213, male-CNS's single pooled row naming three FAFB letters at once)
  that sit **beside** a ladder and may never be added to it. Two numbers depend on a stated choice,
  and the choice lives in the row's `rule`: **66 = the curated 64 names ∪ the 2 `SLP463` rows the
  mapper calls `DN2`** — a granularity tier may mix an annotation with a mapping result only while
  saying so, and `29`'s 64 stays the annotation-only figure — and **127 = `Sub Class == 'DN3'`'s 133
  minus the 6 unmapped `SMP217`**, which get their own tier so the four rows close to 213. "Coarse"
  there means *how the identity arrives* (a FAFB letter where the volume's own names stop), not that
  the evidence is weak: its `curator_coded` column counts the rows that carry a revalidation token,
  which is `27`'s business, not a tier's — on the final 2026-10-05 curation that is 18 of the 127
  coarse DN3, 2 of the 66 annotated and 2 of the 14 coarse DN1p, and the 6 unmapped `SMP217` there are
  the curator's *types*, not tokens, which is why the column cannot be summed down the ladder.
- **A neuron the mapper never mentions can still belong to a clock type — and the emptiness is
  structural, not an oversight** (`32`–`35`). BANC `SMP540` (`720575941461367507`) is the top
  backward / gap-fill(`high`) candidate of FAFB `DN1pD` in **all six** BANC TM VEV cells, yet its
  `pool_category` is EMPTY in every one — the run saw the neuron and never pooled it — so it is in
  no pool, no claim, no disposition file, and no roster: no downstream act could ever reach it. A
  backward/gap-fill hit with an empty `pool_category` is therefore a **near-miss class to grep for
  before asserting "the mapping says nothing"** (it also hits the `examinees` files as the
  ahead-target of rival branches). The verified-addition chain (`32` population → `33` evidence →
  `34` pack → `35` validated table, the BANC mirror of `23`–`26`) is how such a neuron enters a
  published table: tier `verified_added`, `fafb_mapped_type` and `match_annotation` blank,
  `settled_type` by `16.settled_type()` (basis `curated`), claims untouched. Two readings ride
  along and must never be silently dropped: **the name homonym** — BANC `SMP540` vs FAFB's own
  non-clock type `SMP540`, and BANC's `fafb_nblast_match` column actually names a FAFB `SMP540`
  neuron as the best NBLAST match while `fafb_match` says `auto:SMP537` (the type `DN1pD` validly
  claims) — and **the grade**: `adopt ready` rides the unanimous backward top-1 + connectivity rank
  1 of 21 (cosine 0.9996, LOO own-rank 1.6), never the window, which is `DN1pD` in all six cells
  but never strong (best rank_union −0.34). And the count-name trap once more: the live
  `BANC_validated_198.csv` (197 + 1 verified, claims 182) is a different table from the archived
  morning cut of the same name — cite the manifest sha, not the filename.

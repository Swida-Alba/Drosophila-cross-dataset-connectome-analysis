# `26` — the 245-neuron route population published with the s-CPDN3 allocation on it

**Date** 2026-10-03 · **Script** `analysis/26_mcns_validated_245.py`
**Inputs** `data/clock_native_and_mapper/MCNS_native_and_mapper.csv` (`16`),
`data/type_mapping/FAFB-to-MCNS/MCNS_clock_route_population_245.csv` (`23`),
`data/processed/CB4091_SMP217_map_back_FAFB/{CB4091_SMP217_to_FAFB_sCPDN3_mapping.csv, pack_manifest.json}`
(`24` through `25`), `data/clock_mapped/fafb_clock_to_mcns_v1_0.csv` (`15`),
`neuron_indexes/flywire_FAFB_v783/neuron_index.parquet` (AGENTS.md §0's 21 types, re-derived)
**Output** `data/clock_validated_expanded/MCNS_validated_245.csv` — **245 rows × 8 columns, 11,833 bytes,
SHA-256 `bf85b7a9270928a6…`** · `records/2026-10-03_type_mapper-mcns-validated-245/{run_manifest.json, provenance.json}`

**Asked for:** "based on the allocated CB4091 and SMP217, and the `MCNS_native_and_mapper.csv` write a
**MCNS_validated_245.csv** in **data/clock_validated_expanded/**, with the **custom_annotation holding the
allocated results, no more columns than the MCNS_native_and_mapper.csv table**."

## The shape, and what "no more columns" costs

Eight columns, `16`'s, in `16`'s order — the table is `23`'s 245 rows with one column filled, so the
row order is `16`'s 219 in `16`'s own order and then the 26 `route_added` rows (checked positionally,
not assumed: `23` was verified to preserve `16`'s order, and `26` refuses if that ever stops being true).

The constraint has one consequence worth naming: `25` grades each of the 26 — **`ready` ×12, `hold` ×14** —
and a nine-column table would have carried that grade. It does not exist here, so **the grade lives in
`run_manifest.json → graded_rows`**, one entry per bodyId with `window_strength`, `adopt`,
`internal_frame_letter`, `frames_agree` and `adopt_reason`. A letter read out of the CSV without that
manifest is a letter read without its strength: 19 of the 20 `CB4091` rows have no positive
`rank_union` anywhere in their window. That is the honest price of the eight-column shape, and it is
why the manifest, not the CSV, is the object to cite.

## The allocation as published

| male-CNS type | rows | letter | bodyIds |
| --- | --- | --- | --- |
| `SMP217` | 6 | `s-CPDN3A` | 32796, 39416, 55787, 79077, 99524, 103556 |
| `CB4091` | 14 | `s-CPDN3C` | 18681, 36307, 41310, 47043, 55950, 56763, 68760, 69368, 71417, 79028, 81097, 82806, 99620, 551584 |
| `CB4091` | 6 | `s-CPDN3D` | 58554, 67273, 78467, 80517, 80536, 580843 |

The letter is `fafb_type_by_window_rule` — the validator's own union window (top-3 by `rank_union` ∪
top-3 by `jaccard`) that the user's "mostly s-CPDN3C/D" assertion was made on, and the rule `24` was
re-inspected against on 10-03. The **male-CNS-internal frame still says D 15 / B 5 and never C**, and
the two frames agree on 12 of 26; publishing the window rule here is a choice of frame, not a
resolution of the disagreement (`24`'s record §9).

`custom_annotation` now holds **34** values: 8 from `16` (the `user_data/` curations — four
`5thsLNv_LNd6` single-claim rows and four `SMP227` rows including `105297`, which `16` annotates from
`user_data/mcns_mapped_type_annotations.csv` and which enters no claim set) plus the 26 from `24`. The
column therefore mixes two provenances by design; `run_manifest.json → provenance_of_the_column` says
which row came from which.

## What did NOT move: the claim set

`fafb_mapped_type` is non-empty on **219** rows and on **0** of the 26 — every `route_added` row is
blank there. Male-CNS claims stay **204**, BANC 198, and `15`'s `claimed_body_ids` share no bodyId with
the 26 (checked against `fafb_clock_to_mcns_v1_0.csv`, 43 pairs). So this table is *the population with
an annotation*, exactly as `23`'s was the population without one; turning any letter into a claim is
still a `user_data/` curation that cascades `03 → 15 → 16 → 23` and the deck.

## Gates — 21 refusals plus 6 hard stops, each demonstrated on a seeded defect

An empty pass proves nothing, so the gates were run against mutations of their inputs in an isolated
copy of the tree (`/tmp/probe26`, same `DROCAT_ROOT`, scripts copied, data copied then restored). Every
one fired, and the restored baseline passed again:

| seeded defect | what `26` said |
| --- | --- |
| a pack letter set to `CB1537` | "allocated 'CB1537' is not one of AGENTS.md §0's 21 FAFB clock types" (+ census mismatch) |
| a pack letter blanked | "36307: no allocation letter in the pack CSV" |
| one pack row deleted | "26 route_added rows vs 25 allocation rows" + the exact orphan id |
| a `route_added` row given a `fafb_mapped_type` | "so it is a claim, not an allocation" |
| `16`'s header renamed | "column sets differ: 16 […] vs 23 […]" |
| a `16` row's `mapper_status` altered in `23` | "the 219 rows are not 16's table verbatim; columns differing: ['mapper_status (1 rows)']" |
| the same cell altered only in `16` | "…columns differing: ['is_native (1 rows)']" — the check is a comparison, not a trust |
| `15`'s claim list given a `route_added` id | "a route_added neuron is in 15's claim set: ['18681'] — the two bases of AGENTS.md §9 have been merged" |
| `24`'s run bytes changed under a matching pack CSV | "AtoE: 25's pack letter differs from 24's own allocation.csv on ['18681'] — the pack was rebuilt from something else" |
| the pack CSV drifted while the runs stayed | census mismatch **and** the run-tracing failure, both listed |

The last two are the ones worth having: `25`'s CSV is a *derived rebuild*, and this run reads it, so
each published letter is additionally traced to `24`'s own `allocation.csv` in `runs/AtoE/` and
`runs/AtoD/` (`fafb_window_call`, sha `7d72d218ee64…` and `a95f3a7ccfa5…`) — **26/26 identical on both
readings**. Letters therefore cite run bytes, not a packing step.

## One thing this exposed, recorded rather than smoothed over

`25`'s pack CSV **changed bytes between two of its own runs** (`588eca2f9313ab5c` → `18feda82eb2d44df`)
while its letters and censuses stayed identical. Cause: the first build read `24`'s run folders from
`data/processed/type_mapper-cpdn3-allocation-cpdn3_*`, and by the second those had been collected into
the pack's own `runs/`, so a source-path-dependent cell differs. It is now stable — two consecutive
re-runs hash identically — and `26` re-read after the change, so `run_manifest.json → inputs` carries
the digest of the bytes it actually used (`18feda82…`), not the one the first run saw. The letters are
unaffected, and the run-tracing gate above is what proves that rather than asserting it.

## Grading

`provenance.json`: DROCAT `8116216cefe8` on `v4.5.0`, **`drocat_dirty: true`** — DROCAT's head moved
during the day (`c50233e` → this), which is why the instruments in `24` and the pack README name the
older sha. `26` itself imports no DROCAT module (`16.fafb_clock_types()` reads
`neuron_indexes/flywire_FAFB_v783/neuron_index.parquet`, a data file, and the re-derived type count is
**21**, matching §0). Still §5: the *letters* were produced by `24` on a dirty tree, so this is a
working publication of a working allocation — quotable only after a clean-head `24 → 25 → 26`.

## Also in this pass

- **`analysis/25` grew a real idempotency fix.** Its `collect_scene()` used to return `{}` when the CB*
  scene was already in the pack, which would have silently dropped the scene from `pack_manifest.json`
  and the README on the next run. It now looks at **both** addresses, refuses unless exactly one holds
  it, and re-hashes the 14 files against the 09-28 `scene_manifest.json` **whichever** way it is found —
  the same "state the target, don't transform what's on disk" rule `26`'s gates follow. The pack README
  gained a section on the scene, with its layer counts read out of the scene's own
  `*_neuron_info.csv` (`CB1789` 11, `CB1379` 9, `CB2021` 7, `CB1537` 6, `CB1508` 5, `CB1749` 4,
  `CB1798` 2 = 44 neurons / 7 layers) rather than from prose.
- **`user_data/banc_mapped_type_annotations.csv`**: 7 stale `data/{mapped,native}_clock/` path tokens in
  its `evidence_run` cells were re-pointed to `data/clock_{mapped,native}/`. That file is hand-curated
  and committed, so the edit was gated on the thing that matters: the two columns `16` reads
  (`bodyId`, `assigned_fafb_type`) hash **identical** before and after (`4c952fab98a7362c…`), and the
  header and 6-row count are unchanged — no published number can have moved.
- **`15` and `16` re-ran** with `--stamp 20261003_rename_check` to prove the renamed folders are the
  live paths, not directories a text sweep happened to write into. All 8 table digests unchanged;
  `14` was left alone and why is stated in the relocation record.

## Next

1. Nothing here is quotable until `24` runs on a clean DROCAT head; `26` then re-runs in seconds and
   the digest in this record is replaced honestly rather than edited.
2. Adoption is still the separate decision it was in `25`: a `user_data/` table for the 26, then
   `03 → 15 → 16 → 23 → 26` and deck pages 3–4. If the internal frame is preferred over the window
   rule, that is a *different* letter for 14 of 26 neurons — the disagreement has to be settled by a
   curator, not by averaging.
3. If a ninth column is ever wanted (grade, strength, frame), it is a new table, not a change to this
   one: the eight-column shape was asked for and is what `16`'s consumers read.

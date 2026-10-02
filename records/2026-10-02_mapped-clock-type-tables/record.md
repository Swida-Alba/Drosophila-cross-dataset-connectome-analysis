# Mapped clock type tables — FAFB `circadian_clock` → BANC v888 and → male-CNS v1.0

**Date** 2026-10-02 · **Script** `analysis/15_mapped_clock_type_tables.py --stamp mapped1`
**Datasets** source `flywire_FAFB_v783`; targets `banc_v888`, `male-cns:v1.0` · mode `exact`

## Question

What did the type mapper decide for §0's clock population, pair by pair, in each target volume —
as a table on the **claim basis**, which is the only basis AGENTS.md §9 allows behind an assertion
that the mapping *maps* something?

## Inputs, and why none of them is a fresh mapper call

- pair metadata: `01`'s committed exports at
  `data/raw/type_mapping/FAFB-to-{BANC,MCNS}/type_mapper_results/mapping_*_20260928_005147.csv`
  (44 and 43 rows) — immutable per §3;
- the claim decision: `data/processed/type_mapper-clock_profile_groups.json`, `03`'s manifest,
  which is what applied DROCAT's `flow_is_claimed` (plus `03`'s curated male-CNS override).

`15` deliberately does **not** re-run `_compute_type_mapping`. A re-query would let a published
table move when the mapper's cold cache rebuilds, which is the failure §8 records for the 09-27
queue. The decision is inherited from the run that made it.

## Output

| file | rows | claim set | pool union |
| --- | --- | --- | --- |
| `data/mapped_clock/fafb_clock_to_banc_v888.csv` | 44 pairs | **198** | 207 |
| `data/mapped_clock/fafb_clock_to_mcns_v1_0.csv` | 43 pairs | **204** | 219 |

Columns: `source_type, target_type, matched_column, relationship, pair_derivation,
mapping_origin, selected_bridge, source_neurons, target_neurons, claimed_neurons,
claimed_body_ids, pool_target_neurons, pool_target_body_ids`.

Both claim-set totals equal `03`'s exactly — the script **refuses to write** if any neuron `03`
attributes to no pair row, and the per-row `claimed_neurons` sums to the deduped union with no
cross-row double counting (44 and 43 distinct `(source, target)` keys, 0 duplicates).

## The one thing a reader would misread, and what was done about it

The export's `mapping_status` column is **not** an adopted/declined verdict. `flow_is_claimed`
(`src/comparison/mapping_visualization.py:73`) asks only whether the flow's target type is in the
decision's `mapping_target_types`. Measured here:

- BANC: **139 of the 198** claimed neurons sit on rows labelled `valid_split_evidence`
  (29 such rows vs 15 `mapped`).
- male-CNS: **152 of the 204** sit on rows labelled `evidence_only` (32 rows vs 11 `mapped`).

So `15` renames that column to **`pair_derivation`** in the derived table — the raw export keeps
its own name — and adoption is carried solely by `claimed_neurons` / `claimed_body_ids`. Reading
the label as a verdict would have understated the mapping by two-thirds of itself.

## Versions, spelled out

`male-cns:v1.0` and `banc_v888` are the versions this project means, and the filenames say so,
because DROCAT's tree also carries `banc_v626` and `male-cns_v0_9`. §1 forbids mixing versions
inside one analysis; a bare "BANC" in prose is how that starts.

## Status

DROCAT `6ddc867` at write time. These are reads of committed exports plus one manifest, so the
dirty flag does not put the numbers in doubt the way it does a render. Re-running the script at a later head produced byte-identical files, which is the point: these tables read committed artefacts, so a moving DROCAT head cannot change them. — but the mapper decision
these tables carry is `01`'s 09-28 run, whose own grade is in §8.

## Next

If the article cites a pair-level count from here, `ARTIFACT_INDEX.md` §3 already owns the
basis sentence: 198/204 claim, 207/219 pool, 205/204 disclosure-inclusive.

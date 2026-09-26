# 2026-09-26 — clock claim set vs pool union

**Question:** how many bodyIds does the mapper *claim* for the §0 clock
population per target volume, as distinct from how many its pool columns mention?

**Script:** `analysis/02_clock_claim_set_bodyids.py` — re-computes 01's flows
(3.4 s, warm) and applies the panel's own rule: a flow counts only if
`flow_is_claimed(flow)` (adopted target ∈ `mapping_target_types`,
`src/comparison/mapping_visualization.py:73`), pooled through
`mapping_pool_key(...)` → `pools[...]["target_body_ids"]`, exactly as
`ui/components/type_mapping_panel.py:404-428` builds `claimed_by_ds`.

## Results

| Pair | Flows | Claimed flows | **Claim set (target)** | Pool union (target) | Disclosure-only | Claim set (source) | Source out-map |
| --- | --- | --- | --- | --- | --- | --- | --- |
| FAFB→BANC | 44 | 39 | **198** | 205 | 7 | 242 | 0 |
| FAFB→MCNS | 43 | 43 | **204** | 204 | 0 | 212 | **30** |

These are the numbers the Type Mapping panel shows, and they match the user's
reading (198 BANC / 204 MCNS) exactly. DROCAT's own code comment records the same
defect on this same query — counting disclosure pools read **205 where the claim
set is 198** (`type_mapping_panel.py:404-408`).

Two structural points fall out:

- **BANC is the disclosure case.** 5 of its 44 flows are not adopted, and their
  pools contribute 7 bodyIds that the claim set rejects. MCNS adopts all 43
  flows, so its pool union and claim set coincide at 204.
- **MCNS is the out-map case.** Its claim set covers 212 of the 242 source
  neurons: **30 clock neurons sit inside an in-map type but outside every claimed
  pool** — the "out-map members" the panel's count excludes. BANC claims all 242.

## Four numbers, four questions

The same `circadian_clock` query legitimately produces several counts, and they
are not interchangeable:

| Number | What it counts | Where it comes from |
| --- | --- | --- |
| 242 | the §0 source population | `neuron_index.parquet`, `cell_type` filter |
| 219 / 207 | unique target bodyIds named in the exported CSV's `target_body_ids` column (MCNS / BANC) | union over `mapping_…_20260926_142514.csv`, full-population pool basis |
| 205 / 204 | pool union over the pair's flows, disclosure included | `pools[...]` for all flows (BANC / MCNS) |
| **198 / 204** | **the claim set — adopted flows only** | `flow_is_claimed` + `target_body_ids` (BANC / MCNS) |

The 219 is not a mistake: DROCAT pins it as the mapped-view / Type Mapping
target-neuron count, resolved through `mapped_type_targets()`
(`docs/AUTO_TYPE_MAPPING.md:305-312`). It answers "how many neurons do the mapped
targets have", which is a larger question than "how many does this decision
claim".

**Rule adopted (now AGENTS.md §7):** quote the claim set for any mapping the
article asserts, and name the column basis whenever a pool number is used.

## Caveats

`provenance.json` again records `drocat_dirty: true` over the two producing
modules, so these too are working figures; and 02 recounts 01's flows, so a clean
re-run must redo both to stay consistent.

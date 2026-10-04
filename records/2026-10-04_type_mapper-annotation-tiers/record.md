# 31 — annotation tiers

- **Run**: 2026-10-04 13:39, `analysis/31_annotation_tiers.py --volumes BANC,MCNS`
- **Question**: put both rosters on tier ladders -- the admission columns, the disjoint admission partition, and the granularity partition -- and check the requested numbers against the data before publishing them.
- **Datasets / versions**: `banc_v888`, `male-cns:v1.0` (rosters from `16`); `15`'s pair table read only as a witness. No mapper call, so no claim number moves.
- **Provenance**: `provenance.json` carries `drocat_dirty: true`, but no DROCAT code path ran -- three `pd.read_csv`: `16`'s two committed rosters and `15`'s committed pair table. The flag therefore certifies nothing about these numbers; the input digests in the manifest are the reproducibility contract.
- **Outputs**: `data/clock_native_and_mapper/BANC_annotation_tiers.csv` `d170b6d6eaad…` (12 rows); `data/clock_native_and_mapper/MCNS_annotation_tiers.csv` `cb1f7e73f131…` (4 rows); tier sets `data/processed/type_mapper-annotation_tier_sets.json`

## BANC

| tier | label | neurons | % | rule |
| --- | --- | --- | --- | --- |
| t0 | Class == 'circadian_neuron' | 162 | 76.1 | `Class == 'circadian_neuron'` |
| t0 | Sub Class == 'DN3' | 133 | 62.4 | `Sub Class == 'DN3'` |
| t0 | Sub Class == 'DN1p' | 27 | 12.7 | `Sub Class == 'DN1p'` |
| t0 | union of the two admission columns | 213 | 100.0 | `Class == 'circadian_neuron' OR Sub Class == 'DN3'` |
| t1 | Class AND Sub Class 'DN3' | 82 | 38.5 | `Class == 'circadian_neuron' AND Sub Class == 'DN3'` |
| t1 | Class, not 'DN3' | 80 | 37.6 | `Class == 'circadian_neuron' AND Sub Class != 'DN3'` |
| t1 | 'DN3', no Class | 51 | 23.9 | `Sub Class == 'DN3' AND Class != 'circadian_neuron'` |
| t1 | neither | 0 | 0.0 | `Class != 'circadian_neuron' AND Sub Class != 'DN3'` |
| t2 | annotated (64 named + 2 DN2) | 66 | 31.0 | `type in banc_clock_type_set.csv (14 names) OR fafb_mapped_type == 'DN2'` |
| t2 | coarse DN1p (no DN1pA/B name) | 14 | 6.6 | `Sub Class == 'DN1p' AND NOT annotated` |
| t2 | coarse DN3 (mapped, not unmapped) | 127 | 59.6 | `Sub Class == 'DN3' AND NOT annotated AND fafb_mapped_type != ''` |
| t2 | unmapped (SMP217) | 6 | 2.8 | `Sub Class == 'DN3' AND fafb_mapped_type == ''` |

## MCNS

| tier | label | neurons | % | rule |
| --- | --- | --- | --- | --- |
| t1 | typed (native clock name) | 52 | 23.7 | `is_native == 'true'` |
| t2 | map-claimed (no native name) | 152 | 69.4 | `mapper_status == 'claimed' AND is_native != 'true'` |
| t3 | map-reached (pool, not adopted) | 15 | 6.8 | `mapper_status == 'pooled'` |
| t3 | map-reached, named by two FAFB types | 1 | 0.5 | `mapper_status == 'pooled' AND fafb_mapped_type contains ';'` |

## The 5 declined `Sub Class == 'APDN3'` neurons

- Who: 5 neurons, types ['LMTe01', 'LTe71'], all `mapper_status == ['evidence_reached']` with `fafb_mapped_type == ['APDN3']`.
- **BodyId-level granularity: yes, on the expansion side.** Each has exactly one row in the `family`/`curated` cell's `expansion/target_matches.csv` — its own `target_type`, `primary_source_type` APDN3, `primary_in_branch True`, per-neuron `primary_jaccard` (0.238–0.343) and `primary_rank_union` (positive on 2 of 5), a `backward_topN_union` naming up to four rival FAFB APDN3 sources with their ranks, `n_scanned` 137,871, and morphology similarity on 4 of 5 (LTe71 has none).
- **What is missing is an adjudication, not a resolution.** 0 rows in `validation/validation_results.csv` (223 adjudicated) and 0 in `validation/pool_categories.csv` (198 pool targets); not among the curator's 77 `unmatched` targets. They appear 23 times in `validation/examinees.csv` as `ahead_target_bodyId` — rival ahead of other candidates, never a candidate with a verdict.
- `15`'s pair rows explain `16` directly: {"APDN3->APDN3": {"claimed_neurons": 7, "claimed_of_the_5": [], "pair_derivation": "mapped", "valid_of_the_5": [], "valid_target_neurons": 7}, "APDN3->LMTe01": {"claimed_neurons": 0, "claimed_of_the_5": [], "pair_derivation": "mapped", "valid_of_the_5": ["720575941457820998", "720575941481759139", "720575941498950562", "720575941681970109"], "valid_target_neurons": 4}, "APDN3->LTe71": {"claimed_neurons": 0, "claimed_of_the_5": [], "pair_derivation": "mapped", "valid_of_the_5": ["720575941482278083"], "valid_target_neurons": 1}}. So the all-valid union names all five and no adopted flow claims any — which is what `evidence_reached` means. The `APDN3→APDN3` pair carries the 7 adopted ones.
- **Where this run's ladder puts them**: t2 'annotated (64 named + 2 DN2)' -- all 5, because the curation counts LMTe01/LTe71 as clock names (5/5 of the curated name set). Their fine identity is BANC's own curation, not the mapping, so they are not coarse — the decline is on the claim axis, not the annotation axis.

## Numbers checked against the request
- BANC t0/t1: 162, 133, 82, 80, 51 all reproduce; `neither` is 0, so the two admission columns cover the 213 between them.
- BANC granularity: 66 / 14 / 127 / 6 sums to 213 and is pairwise disjoint, **but** 127 is `Sub Class == 'DN3'` (133) minus the 6 unmapped, and 66 is the curated 64 plus the 2 `SLP463` rows the mapper calls DN2. Both choices are in the rule column, and `29`'s annotation-only 64 stays published beside them.
- male-CNS: 52 / 152 / 15 sums to 219, disjoint, and the 52 are all inside the 204 claims. One of the 15 pooled rows (`105297`) names three FAFB letters at once.

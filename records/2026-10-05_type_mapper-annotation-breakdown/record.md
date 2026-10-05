# 29 — annotation breakdown

- **Run**: 2026-10-05 18:13, `analysis/29_annotation_breakdown.py --volumes BANC,MCNS`
- **Question**: how much of each volume's clock population is *named*, how much is only Class / Sub Class (BANC) or only mapped (male-CNS), and how the categories overlap when one neuron sits in several at once.
- **Datasets / versions**: `banc_v888` (roster and its own index), `male-cns:v1.0` (roster). No mapper call, so no claim number is produced or restated.
- **Bases**: `16`'s rosters (BANC 213 rows, male-CNS 219). Name sets from `user_data/banc_clock_type_set.csv` (14 names) and `user_data/mcns_native_clock_types.csv` (10), resolved through `08.curated_ids()`.
- **Parameters**: `SUB_CLASS_ADMITS = ['LPN', 'APDN3']` is the article's formula for *fine annotated*; fine typed is derived structurally from it (a curated name not merely inherited from its own Sub Class label), never as a second hand-written name list. Index columns read for coverage: `Class`, `Sub Class`, `type`, `status`, `proofread` and `fafb_cell_type`, `fafb_alignment_cell_type`, `malecns_cell_type`, `hemibrain_cell_type`, `Alternative Cell Type(s)`, probed with `(?:DN1|DN2|DN3|LNv|LNd|LPN|APDN|CPDN|5th)` — anchored for the layer test, unanchored for the outside-population sweep, which is what surfaces LN-DN1/LN-DN2. CSVs are written `lineterminator="\n"` (§5), and there is no `--stamp`: these are plain-named deliverables beside their source roster.
- **Inputs by digest**: `data/clock_native_and_mapper/BANC_native_and_mapper.csv` `33f14dc41c93…`; `data/clock_native_and_mapper/MCNS_native_and_mapper.csv` `ff427466ed6c…`
- **Gates that must pass before anything is written** (10): roster rows == unique bodyIds == the published population (213 BANC / 219 male-CNS); BANC: the article's fine-annotated formula == banc_clock_type_set.csv's 14 names via 08.curated_ids() (64 == 64), XOR-tested so neither side can drift alone; BANC: fine annotated − Class == 0, so the name tier is a strict subset of Class; BANC: the 8 exclusive combination cells sum to exactly 213 with 'none of the three' == 0; BANC: 08's published partition reproduced (Class 162, DN3 133, A∩C 82, A−C 80, C−A 51); BANC: Class ∪ Sub Class {DN3, APDN3, LPN} over the index == the roster's 213 bodyIds; BANC: the only clock names any OTHER index layer offers for an accession-named row are hemibrain's 2 `auto:` propagations; a curated one in any layer refuses the run; male-CNS: fine typed − claimed == 0, and fafb_clock_type filled on exactly the 52; male-CNS: every multi-valued fafb_mapped_type cell carries a curated pick; roster digests re-checked after writing, so a breakdown cannot certify a population it silently edited

## BANC

| block | label | neurons | rule |
| --- | --- | --- | --- |
| population | BANC clock population | 213 | `all rows of data/clock_native_and_mapper/BANC_native_and_mapper.csv` |
| category | class: circadian_neuron | 162 | `Class == 'circadian_neuron'` |
| category | sub class: APDN3 | 12 | `Sub Class == 'APDN3'` |
| category | sub class: DN1a | 4 | `Sub Class == 'DN1a'` |
| category | sub class: DN1p | 27 | `Sub Class == 'DN1p'` |
| category | sub class: DN3 | 133 | `Sub Class == 'DN3'` |
| category | sub class: LNd | 12 | `Sub Class == 'LNd'` |
| category | sub class: LPN | 7 | `Sub Class == 'LPN'` |
| category | sub class: (blank) | 18 | `Sub Class == ''` |
| category | fine typed | 52 | `fine annotated AND NOT (Sub Class in ['LPN', 'APDN3'] unless type == Sub Class)` |
| category | fine annotated | 64 | `fine typed OR Sub Class in ['LPN', 'APDN3']` |
| category | mapper status: claimed | 198 | `mapper_status == 'claimed'` |
| category | mapper status: pooled | 2 | `mapper_status == 'pooled'` |
| category | mapper status: evidence_reached | 7 | `mapper_status == 'evidence_reached'` |
| category | mapper status: not_mapped | 6 | `mapper_status == 'not_mapped'` |
| combination | type + Class + Sub Class | 48 | `fine annotated AND Class == 'circadian_neuron' AND Sub Class != ''` |
| combination | type + Class, no Sub Class | 16 | `fine annotated AND Class == 'circadian_neuron' AND Sub Class == ''` |
| combination | type + Sub Class, no Class | 0 | `fine annotated AND NOT Class == 'circadian_neuron' AND Sub Class != ''` |
| combination | type only | 0 | `fine annotated AND NOT Class == 'circadian_neuron' AND Sub Class == ''` |
| combination | Class + Sub Class, no name | 96 | `Class == 'circadian_neuron' AND NOT fine annotated AND Sub Class != ''` |
| combination | Class only | 2 | `Class == 'circadian_neuron' AND NOT fine annotated AND Sub Class == ''` |
| combination | Sub Class only | 51 | `Sub Class != '' AND NOT Class == 'circadian_neuron' AND NOT fine annotated` |
| combination | none of the three | 0 | `NOT fine annotated AND NOT Class == 'circadian_neuron' AND Sub Class == ''` |
| combination | union of the three levels | 213 | `fine annotated | Class | Sub Class` |
| tier | 1: named type | 64 | `type -> Class -> Sub Class, first test that fires: fine annotated` |
| tier | 2: Class only | 98 | `type -> Class -> Sub Class, first test that fires: NOT fine annotated AND Class == 'circadian_neuron'` |
| tier | 3: Sub Class only | 51 | `type -> Class -> Sub Class, first test that fires: NOT fine annotated AND NOT Class == 'circadian_neuron' AND Sub Class != ''` |
| tier | 4: unresolvable | 0 | `type -> Class -> Sub Class, first test that fires: NOT fine annotated AND NOT Class == 'circadian_neuron' AND Sub Class == ''` |
| tier | tiers 1+2+3 | 213 | `the disjoint reading of the population` |
| residue | Class - fine annotated | 98 | `in Class, not in fine annotated` |
| residue | Class - Sub Class | 18 | `in Class, not in Sub Class` |
| residue | Sub Class - Class | 51 | `in Sub Class, not in Class` |
| residue | Sub Class - fine annotated | 147 | `in Sub Class, not in fine annotated` |
| residue | fine annotated - Class | 0 | `in fine annotated, not in Class` |
| residue | fine annotated - Sub Class | 16 | `in fine annotated, not in Sub Class` |
| residue | Sub Class - Class or fine annotated | 51 | `in Sub Class, not in Class or fine annotated` |
| residue | Class - Sub Class or fine annotated | 2 | `in Class, not in Sub Class or fine annotated` |
| coverage | accession id, but the mapper names a FAFB clock type | 143 | `NOT fine annotated AND fafb_mapped_type != ''` |
| coverage | no fine name from BANC or the mapper | 6 | `NOT fine annotated AND fafb_mapped_type == ''` |
| coverage | fine typed inside Class | 52 | `fine typed AND Class == 'circadian_neuron'` |
| coverage | curator rejections (match_annotation) | 22 | `match_annotation != ''` |
| coverage | curator types (custom_annotation) | 12 | `custom_annotation != ''` |
| coverage | other naming layer: fafb_cell_type | 0 | `BANC index fafb_cell_type (auto: prefix stripped) names a clock type for a roster row that is not fine annotated` |
| coverage | other naming layer: fafb_alignment_cell_type | 0 | `BANC index fafb_alignment_cell_type (auto: prefix stripped) names a clock type for a roster row that is not fine annotated` |
| coverage | other naming layer: malecns_cell_type | 0 | `BANC index malecns_cell_type (auto: prefix stripped) names a clock type for a roster row that is not fine annotated` |
| coverage | other naming layer: hemibrain_cell_type | 2 | `BANC index hemibrain_cell_type (auto: prefix stripped) names a clock type for a roster row that is not fine annotated` |
| coverage | other naming layer: Alternative Cell Type(s) | 0 | `BANC index Alternative Cell Type(s) (auto: prefix stripped) names a clock type for a roster row that is not fine annotated` |
| coverage | BANC's own status flags | 61 | `index status != ''` |
| coverage | BANC index proofread == FALSE | 25 | `index proofread == 'False'` |
| coverage | clock-named in BANC, outside this population | 8 | `index type contains a clock token (substring) AND bodyId not in the roster` |

## MCNS

| block | label | neurons | rule |
| --- | --- | --- | --- |
| population | MCNS clock population | 219 | `all rows of data/clock_native_and_mapper/MCNS_native_and_mapper.csv` |
| category | mapped: claimed | 204 | `mapper_status == 'claimed'` |
| category | mapped: pooled | 15 | `mapper_status == 'pooled'` |
| category | fine typed | 52 | `is_native == 'true' AND type in mcns_native_clock_types.csv` |
| category | FAFB parent named | 52 | `fafb_clock_type != ''` |
| census | type: l-LNv | 8 | `type == 'l-LNv'` |
| census | type: s-LNv | 8 | `type == 's-LNv'` |
| census | type: 5thsLNv_LNd6 | 4 | `type == '5thsLNv_LNd6'` |
| census | type: LNd_b | 4 | `type == 'LNd_b'` |
| census | type: LNd_c | 6 | `type == 'LNd_c'` |
| census | type: LPN_a | 4 | `type == 'LPN_a'` |
| census | type: LPN_b | 2 | `type == 'LPN_b'` |
| census | type: DN1a | 4 | `type == 'DN1a'` |
| census | type: DN1pA | 8 | `type == 'DN1pA'` |
| census | type: DN1pB | 4 | `type == 'DN1pB'` |
| combination | fine typed + claimed | 52 | `fine typed AND mapper_status == 'claimed'` |
| combination | fine typed + pooled | 0 | `fine typed AND mapper_status == 'pooled'` |
| combination | fine typed, neither claimed nor pooled | 0 | `fine typed AND NOT (mapper_status == 'claimed' OR mapper_status == 'pooled')` |
| combination | claimed, no native clock name | 152 | `mapper_status == 'claimed' AND NOT fine typed` |
| combination | pooled, no native clock name | 15 | `mapper_status == 'pooled' AND NOT fine typed` |
| combination | union of named and claimed | 204 | `fine typed | claimed` |
| coverage | two FAFB types named for one neuron | 8 | `fafb_mapped_type contains ';'` |
| coverage | settled by the curator's pick | 8 | `multi-valued AND custom_annotation != ''` |
| coverage | mapped-only neurons | 167 | `is_native == 'false'` |

## Reading

- BANC's three annotation levels overlap: Class 162, Sub Class 195 across 6 labels (133 of them DN3), fine annotated 64. Only the `combination` and `tier` blocks are disjoint.
- **The ladder is two steps, not three.** `fine annotated − Class = 0`: all 64 named neurons also carry `circadian_neuron`, so 64 named / 98 Class-only / 51 Sub-Class-only closes the 213 with no residue.
- The 51 are the s-CPDN3 block BANC's Class column never reaches (CB1011/CB1338/CB1770/CB1791/CB3252/SMP217/SMP229) -- `08`'s C − A, reproduced.
- 143 of the 149 neurons BANC leaves accession-named are named by the FAFB mapping (s-CPDN3A-E 125, DN1pC-E 14, l-CPDN3 2, DN2 2), and 6 (all SMP217) have no fine name from either source. No other BANC naming layer offers a *curated* clock name to any of them -- the only two hits are hemibrain's `auto:` propagations (auto:DN1pA on SLP463, auto:LNd on aMe13), and both disagree with the mapper's own name.
- BANC's own index flags 6 of the 213 `NOT_AN_DN`, 6 `UNROOTED`, 25 not proofread -- quality of the trace, not of the annotation, and reported as coverage.
- `DN1-l` (2) and `LN-DN1`/`LN-DN2` (1/5) are clock-named in BANC but outside the population entirely, so a breakdown from this roster cannot see them.

## Reading (male-CNS)

- One inclusion chain: 52 fine typed ⊂ 204 claimed ⊂ 219 population. `fine typed − claimed = 0`, gated.
- Its roster has no Class/Sub Class columns, so the 3-level shape is BANC-only; the male-CNS half is a 2-set census plus the per-name census of the 10 curated names.
- 8 neurons are named by two FAFB types and all 8 carry the curator's pick, so nothing here depends on reading a `;` cell's first token (AGENTS.md §9).

## Decisions
- The formula *fine annotated = fine typed + Sub Class ∈ {LPN, APDN3}* is implemented structurally (a name not merely inherited from its Sub Class label) and then gated equal to the curated 14 names, so a curation edit surfaces instead of drifting.
- `Sub Class == ''` is published as its own label (18 neurons) rather than dropped: the labels must sum to the population for the census to be checkable.
- BANC's other naming layers, `status` and `proofread` are coverage, not annotation; a partly filled layer (malecns_cell_type on 80/213) can never carry a basis.
- The basis is `16`'s 213-row roster, not `27`'s 196. Measured on the 196 the same tests read Class 149, DN3 117, fine annotated 63, LPN 6, and DN1p/APDN3/LNd/DN1a/blank unchanged -- if the article later quotes a validated-basis breakdown, that is a second run with its own basis named.

## Next
- Nothing is owed here: the counts are reproducible from the committed rosters, and `run_manifest.json` holds the gate values.
- If a figure wants one number for "BANC names its clock neurons", it is 64 of 213 (30.0%) -- or 207 of 213 once the mapper's names are allowed to count as identity.
- Files: data/clock_native_and_mapper/BANC_annotation_breakdown.csv, data/clock_native_and_mapper/MCNS_annotation_breakdown.csv.

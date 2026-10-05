# 2026-10-05 — `32`: BANC's verified population, 213 + the SMP540 the mapping never mentions

**Question.** A BANC neuron can sit outside `16`'s 213-neuron roster and still be, by a person's
verified reading, a candidate of a FAFB clock type. Male-CNS answered that situation with its 26
`route_added` neurons (`analysis/23`). BANC's first such neuron is `SMP540`
(`720575941461367507`): `pool_category` is EMPTY in every BANC TM VEV cell — in no pool, no claim,
no disposition file — yet the backward pass names FAFB `DN1pD` as its top source and the curator
verified the candidacy by eye. Can the roster and the verified addition live in ONE table, with the
addition's tier named instead of implied?

**Script.** `python analysis/32_banc_verified_population.py` (first run this stamp). Inputs: the
curation `user_data/banc_verified_additions.csv` (Step 1), `16`'s BANC build (drift-checked against
the committed CSV — equal), `15`'s pair table (44 pairs scanned over claimed/pool/valid columns —
the bodyId is mentioned by none), the 77 curated dispositions (not among them), `27`'s 197 table
and manifest (not a removal, not a retyped survivor), `14`'s native table (`is_native=false`),
the banc_v888 index (identity: one row, type `SMP540`, `Class`/`Sub Class` both empty — outside
A∪C by the dataset's own labelling), and the curated `family` cell as witness.

**Output.** `data/type_mapping/FAFB-to-BANC/BANC_clock_verified_population_214.csv` — 214 rows ×
`16`'s ten columns: the 213 verbatim in `16`'s order (`claimed` 198 · `pooled` 2 ·
`evidence_reached` 7 · `not_mapped` 6) + 1 `verified_added` row (blank `fafb_mapped_type`/
`custom_annotation`/`match_annotation`), appended last.

**The witness gate is the structural why.** The curated cell's `target_matches` row for SMP540
exists with an EMPTY `pool_category` — the run saw the neuron and never pooled it, which is exactly
why no downstream act (roster, disposition, validated table) ever reached it. And the cell's
backward top-1 is `DN1pD:720575940612153842` on BOTH branches the neuron appears on (the
`DN1pD`/SMP537 branch, evidence `high`, and the `s-CPDN3C`/CB2568 branch, evidence `medium`).

**Claims.** Nothing moves: `15`/`16` are untouched, BANC stays 198 there and 182 in the 197
validated basis (AGENTS.md §9).

**Rival reading recorded, not dropped.** BANC's own index names FAFB `SMP540`
(`720575940616330011`, a NON-clock type) as this neuron's best FAFB NBLAST match — the name
homonym — while `fafb_match` says `auto:SMP537`, the type `DN1pD` validly claims. The curation CSV
carries both; the evidence pack (`34`) must carry them too.

**Next.** `33` assembles the full map-back evidence (TM VEV across all six cells, connectivity vs
the claimed DN1pD, the runs' own morphology scores, window + grade), `34` packs it, `35` publishes
the validated table on the 197 base.

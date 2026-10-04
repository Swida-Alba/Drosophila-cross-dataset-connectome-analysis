# TM VEV pipeline visualization series — two hand-rendered flowcharts

**Date:** 2026-10-04
**Question:** The user keeps a pipeline sketch of DROCAT's TM VEV validation
pipeline (`~/Downloads/TMVEV_pipeline_edgelist.csv`, 9 nodes / 10 edges). Can
it be made **figure-to-CSV traceable** — every node a value a reader can grep
in a TM VEV export, every edge a dependency the code actually has — and then
compressed into the chain the BANC/MCNS clock production actually used?

**Scripts run (this repo, not `analysis/`):**
`data/TMVEV_pipeline_viz_series/01_full_pipeline_render.py` and
`…/02_production_series_render.py`. These are **render scripts living beside
their deliverables** at the user's instruction, not numbered analysis
operations — they re-derive nothing from data, so they take no §7 row; the
index row is `ARTIFACT_INDEX.md` §2.18.

**Inputs:** the module docstring of DROCAT's
`src/comparison/mapping_validation.py` (the normative stage list, stages
1 / 2 / 3 / 4 / 5 / 5b / 5c / 6) plus `RUN_FILE_LAYOUT`; this session's audit
of the user's sketch against that docstring. No dataset, no cache, no
connectome read.

**Outputs:** `data/TMVEV_pipeline_viz_series/` — two generations, each an
edgelist CSV + self-contained render script + interactive HTML, plus a
`README.md` stating the series rules. Per-file SHA-256 in
`run_manifest.json`.

**Renderer:** `comparison.mapping_visualization._vispath_html` →
`VisualizePath._plot_cytoscape_network` (the vendored vispath package), layout
`dagre` (left-to-right), `node_shape='round-square'`, one colored legend group
per pipeline role, uniform `weight=1` (never a flow quantity — the 09-28
flow-network precedent). The full stage names, the gating/advisory distinction
and the derivation numbers live in the **hover titles**, so a short label on
the page still resolves to an export column.

## Main results

**The audit (why generation 01 differs from the user's sketch).** Four of the
sketch's nine node names appear nowhere in the pipeline code (`Validated`,
`Expanded Analogues`, `Backward Matching`, `Out-Map Homologs` — real
vocabulary: the tiers `verified_strong/verified/borderline/unmatched`, the
expansion categories `sibling/candidates/family/relative/examinees`, stage 5d
backward pass, stage 5c out-map expansion). Three edges misstate dependencies:
morphology scores the *scan's* rows (resolve → scan → morphology, not
Type map → Morphology); `Backward Matching → Out-Map Homologs` names a
dependency that does not exist (parallel branches off the scan); the chain
into `Candidates` under-represents connectivity qualification. Missing
entirely: the top-`rank_top_k` window (the thing BANC's 77 `unmatched` pool
targets — 60 kept / 17 failed — are read through), gap fill, the pooling
mode, and the morphology self-calibration AUC ≥ 0.65.

**Generation 01** (`01_full_pipeline.*`, 10 nodes / 13 edges) — the full
pipeline with the corrected vocabulary and dependencies; verified in-browser
(10 nodes, 13 connections, group legend; `verify_gen01_full_pipeline.png`).

**Generation 02** (`02_production_series.*`, 8 nodes / 8 edges) — the
BANC/MCNS clock production chain, **intervened by the user** (their four
calls, recorded verbatim):

1. **Tiers merged into `Conn scan`** — the verdict tiers are the scan's own
   output; the hover carries them and the "unmatched = window miss, not a
   refutation" reading.
2. **Out-map merged into `Exp. bins`** — the out-map surface folds into the
   expansion family ("exploratory, never fills" stays in the hover).
3. **`Pooling` removed** — not used in the BANC/MCNS clock production case
   (the production cells are `family`, curated and full).
4. **`Backward` → `Gap fill` → `Target matches` serialized**, ending in a
   finale node **`Validated pops`** =
   `data/clock_validated_expanded/{BANC_validated_196, MCNS_validated_245}.csv`.

The serialization order is the pipeline's **run order** (stage 5d → 3b → 5e),
not the sketch's listing order — the only order every citation survives; the
"consumes appeared targets, not the fill" nuance sits on the
Gap fill → Target matches edge hover. The finale carries the user's two data
interventions in its hover (the curator's 60-kept / 17-failed revalidation of
the 77 `unmatched` pool targets; the union window — top-3 rank_union ∪ top-3
jaccard on `expansion/target_matches.csv` — that allocated the 26
`route_added` letters). Verified in-browser: the chain and the roster bypass
draw, the legend reads `resolve (1) · scan (1) · morphology (1) · expansion
surfaces (1) · serialized passes (3) · the validated results (1)`
(`verify_gen02_production_series.png`).

**One deliberate non-intervention:** the roster bypass edge
`Conn scan → Validated pops` survives serialization. The finale is a JOIN —
TM VEV evidence plus the mapper's roster/claim bases (198 / 204, from 15/16)
plus each volume's own annotation — and dropping the bypass would say
otherwise (the §9 failure mode this repo indexes counts to stop).

## Decisions

- **Location.** `data/TMVEV_pipeline_viz_series/` by the user's instruction;
  it sits outside every `.gitignore` prefix, so the seven files are tracked
  candidates (1.9 MB HTML each — under the 100 MB cap; uncommitted at record
  time).
- **Naming.** `NN_<name>_{edgelist.csv,render.py,html}` so the series can
  grow; the `README.md` in the folder is the naming and re-render authority.
- **No weight column.** The edgelists carry `source,target,kind`; a uniform
  weight column invites a flow reading the figure cannot support.
- **Provenance of the renders.** Both generations rendered 2026-10-04
  (~12:30 in `~/Downloads`, re-rendered ~12:57 in the folder; gen 01's
  re-render reproduced its byte count). DROCAT read `8883cdd` **clean** just
  before the first render and `d235e6c9` **clean** at record time; the one
  commit between them touches nothing on the render import path
  (`git diff 8883cdd..d235e6c9` over `mapping_visualization.py`,
  `vispath-subproject/`, `mapping_validation.py` is empty). `provenance.json`
  records the tree; the figures remain **working figures** by construction —
  hand-made node/edge tables, not data products.

## Review round (2026-10-04, later) — generation 03

The user reviewed the original sketch against generation 02 and issued two
corrections, implemented as **generation 03**
(`03_production_series_reviewed.{csv,py,html}`, 9 nodes / 8 edges; verified
in-browser, `verify_gen03_production_series_reviewed.png`):

1. **The finale was two populations and is now split.** `Validated pops`
   conflated the validated **mapping** results with the validated
   **candidates/gap fills**:
   - `Validated mapping` = BANC_validated_196.csv (213 − 17 failures, 181
     claims) plus MCNS_validated_245.csv's 219 mapper rows (204 claims +
     15 pooled) — fed by the roster bypass.
   - `Validated fills` = MCNS_validated_245.csv's 26 `route_added` rows
     (CB4091 20 + SMP217 6) — fed by the serialized tail
     (Homolog matches → here, the union-window allocation).
   The split is honest to the data flow and the two CSVs straddle it at row
   level, so both hovers name which rows of which file they mean. dagre makes
   the separation visible: `Validated mapping` sits directly off
   `Connectivity scan` (its only input) — the mapping population never passes
   through the tail, which is the distinction the user drew.
2. **Human-friendly names.** Conn scan → `Connectivity scan`, Morph →
   `Morphology`, Exp. bins → `Expansion`, Backward → `Backward labels`
   (stage 5d labels the bins), Target matches → `Homolog matches` (the
   Homolog·backward panel), Type map → `Type mapping`, Validated pops →
   the `Validated mapping` / `Validated fills` pair.

Generation 02 stays in the folder as the single-finale reading; generation 03
is the reviewed one.

**Same-day overwrite of generation 03 (user's instruction): two user-end
verification paths added.** The user then asked for edges "which is a user-end
verification" — a person's reading, not a pipeline pass — drawn as a distinct
`user-end` edge kind and a distinct teal group `user-end verification`
(10 nodes / 11 edges, overwritten in place; verified in-browser,
`verify_gen03_user_end_paths.png`):

- **Morphology → Validated mapping**: the user-end verification of the
  mapping results reads morphology — the curator's 60 kept verdicts are
  "fits the morphology of the branch (the miss is the ranking, not the
  trace)", and the 17 failures are morphological (fragments 68–295 nm of
  cable, median 102; wrong soma location), evidenced on the annot4/annot5
  portrait scenes.
- **Gap fill → `Morphology verification` → Validated fills**: a new linker
  node, parallel to Homolog matches, also a user-end process — the
  candidates/gap-fill side verified by arbor as well as by backward matches.
  Its hover carries the calibration (morph_nblast excluded 0.24 vs a 0.20
  floor with 64% landing on C; vector_v2 D-blind 0/5) and the frame split
  (internal D 15 / B 5 vs the window rule's C 14 / D 6, agreeing on 12/26 —
  the pack keeps both frames, never reconciles).

The graph is now symmetric: each finale has one pipeline-path input (roster
bypass / Homolog matches) and one user-end morphology input. `kind=user-end`
in the edgelist marks exactly the three edges the user added.

**Second overwrite of generation 03 (user's instruction, r3): topology
corrections and renames.** The user then refined the flow itself, overwritten
in place (final state **9 nodes / 10 edges**, `verify_gen03_r3.png`):

- **Connectivity scan → Forward expansion directly**; `Morphology →
  Expansion` removed — the categories are the scan's own rows, binned;
  morphology contributes the qualification flag (assigned after stage 5 so
  it is known).
- **`Connectivity scan → Validated mapping` removed** — the roster now
  reaches the validated mapping **through the morphology**
  (Connectivity scan → Morphology → Validated mapping, the user-end edge
  from r2 becoming the only path in).
- **Renames:** Expansion → `Forward expansion`, Backward labels →
  `Backward matches` (the forward/backward pair), Morphology verification →
  `Morphology qualification` — the pipeline's own term (`morph_qualified`
  rule v3, `comparison.morph_bars`), so the figure's vocabulary converged
  back onto the code's.
- **New edge** `Backward matches → Morphology qualification`: the backward
  matches' candidates must pass the qualification rule to count
  (`morph_failed=True` otherwise).
- **`Homolog matches` merged INTO `Gap fill`** — the Homolog·backward panel
  (stage 5e, `expansion/target_matches.csv`) now lives in Gap fill's hover,
  and the union-window allocation edge runs Gap fill → Validated fills.

The rendered topology after r3: one chain
Type mapping → Connectivity scan → Forward expansion → Backward matches →
Gap fill → Validated fills, with two user-end branches off it
(Backward matches / Gap fill → Morphology qualification → Validated fills)
and the roster path Connectivity scan → Morphology → Validated mapping.

**Third overwrite of generation 03 (user's instruction, r4): two edges
removed** — `Backward matches → Morphology qualification` and
`Gap fill → Validated fills` (final state **9 nodes / 8 edges**,
`verify_gen03_r4.png`). The resulting figure is ONE chain
Type mapping → Connectivity scan → Forward expansion → Backward matches →
Gap fill → Morphology qualification → Validated fills, plus the roster branch
Connectivity scan → Morphology → Validated mapping.

**Mismatch review the removals requested (recorded here because it is the
decision trail, not chat):**

- **The `Backward matches → Morphology qualification` removal is a fidelity
  GAIN.** The backward pass is advisory and never gates (stage 5d), so it
  never fed the qualification rule; r3's edge was the user's addition and
  r4 correctly removes it.
- **The `Gap fill → Validated fills` removal leaves ONE critical mismatch if
  the figure is read without the hovers.** The published letters in
  `MCNS_validated_245.csv` are the **union window's** — the connectivity
  reading over `expansion/target_matches.csv` (top-3 rank_union ∪ top-3
  jaccard): CB4091 → s-CPDN3C ×14 / s-CPDN3D ×6, SMP217 → s-CPDN3A ×6. The
  morphology frame DISAGREES (internal D 15 / B 5, agreeing on only 12 of
  26) and is kept beside, never averaged. With Homolog matches merged into
  Gap fill (r3) and the Gap fill → Validated fills edge removed (r4), the
  connectivity evidence line no longer reaches the fills at all — the
  figure's only input to that population is `Morphology qualification →
  Validated fills`, which asserts the letters are morphology's. That
  inverts the published basis (the §9 class: a count with the wrong basis).
- **Mitigation in place:** the one remaining edge's hover now states the
  basis explicitly ("the PUBLISHED letters are the union window's …; this
  morphology frame answers D 15 / B 5 and agrees on only 12 of 26 — the
  pack records both frames and never averages them"), and the
  `Validated fills` node hover carries the allocation source. So the as-is
  reading is safe **only through the hovers**; the drawn topology alone
  attributes the fills to morphology.
- **Two secondary notes, non-critical:** (1) as a GENERIC pipeline reading
  the modified shape is the gap-fill levels logic itself (proposals qualify
  through the morph bars; `high` = candidates passing the bars), so the
  chain Gap fill → Morphology qualification → Validated fills is the
  pipeline's own gate structure; (2) the 26 `route_added` neurons are not
  literally gap-fill proposals — the MCNS→FAFB cell's gap_fill had zero
  `high` rows and the 26 were never in any pool — they are route-closure
  neurons allocated by the window rule.

**Fourth overwrite of generation 03 (user's instruction, r5): the
interpretation renames.** The user resolved r4's mismatch by interpretation —
"the validated fills are finally validated by the user's morphology
estimation, after the TM VEV's own morph qualification. The program end
mostly focused on the connectivity pool (then verified by the user) and a
low morph gate" — and asked for a renaming pass to make the flow say it.
Two renames (final state 9 nodes / 8 edges, `verify_gen03_r5.png`):

- **`Gap fill` → `Connectivity pool`** — the program end focuses HERE: the
  gap_fill levels and the merged Homolog·backward union window are the
  connectivity pool's answer, and the levels already encode the TM VEV's own
  LOW morph gate (high = candidates passing the morph bars, `morph_qualified`
  rule v3) — a gate, not an allocator.
- **`Morphology qualification` → `User morphology estimation`** — the final
  validation of the fills is the USER's arbor estimation, applied after that
  gate; the published letters remain the window rule's (connectivity), with
  the estimation's internal frame (D 15 / B 5, agreeing 12/26) kept beside,
  never averaged.

With the renames the drawn topology now states the user's reading on its
face: the program's connectivity pool is finally validated by the user's
morphology estimation. The r4 mismatch is closed by interpretation plus
naming — the hovers keep the published basis (window rule C 14 / D 6 + A 6)
beside the estimation, and `ready 12 / hold 14` stays quoted with any letter.

**Fifth overwrite of generation 03 (user's instruction, r6): five renames
+ Title Case.** Final node set, every word capitalized (9 nodes / 8 edges,
`verify_gen03_r6.png`): `Type Mapping`, `Connectivity Comparison` (was
Connectivity scan), `Morphology Validation` (was Morphology — the program's
stage-5 scoring pass), `Forward Expansion`, `Backward Matches`,
`Connectivity Candidates` (was Connectivity pool), `Morphology
Qualification` (was User morphology estimation — back to the pipeline's own
term, now carrying both layers: the TM VEV's LOW morph gate AND the user's
final estimation that validates the homologs), `Validated Mapping`,
`Validated Homologs` (was Validated fills). The group legend labels are
Title Case too. The r5 interpretation is unchanged and now reads:
Connectivity Candidates (the program's connectivity focus, low morph gate
encoded in the levels) → Morphology Qualification (the user's final
estimation after that gate) → Validated Homologs.

**Sixth overwrite of generation 03 (user's instruction, r7): the
qualification/validation swap.** The user swapped the two morphology names
between the program side and the user side (9 nodes / 8 edges,
`verify_gen03_r7.png`; groups and colours unchanged):

- The **stage-5 scoring pass** on the roster branch (purple) is now
  **`Morphology Qualification`** — where the `morph_qualified` rule (v3,
  `comparison.morph_bars`) is actually computed, so the name now sits on the
  node that owns the rule; its user-end edge into `Validated Mapping`
  (the curator's morphological verification) is unchanged.
- The **user-end layer** on the homologs chain (teal) is now
  **`Morphology Validation`** — the TM VEV's low gate plus the user's final
  estimation that validates the homologs (the r5 reading, unchanged).

The swap lands each name closer to its pipeline meaning: `morph_qualified`
is program-side (computed at stage 5), and "validation" is the user's final
act on both chains.

## Next steps

- If a generation is adopted article-facing, re-check its hover titles
  against the docstring and re-render on the then-current head; a §7 row
  becomes worthwhile only if the render scripts move into `analysis/`.
- A static PNG/PDF export of generation 02 for the manuscript, if wanted.

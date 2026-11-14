# photo-to-descending with a clock-including summary

- **Date:** 2026-11-01 (production started 2026-10-31 23:56)
- **Question:** Do the photo sources that reach the 32 clock types also reach
  the descending neurons, and which photo→DN paths pass through a clock
  neuron?
- **Scripts:** `analysis/165_photo_to_descending_production.py`;
  `analysis/166_photo_to_descending_views.py`;
  `analysis/167_photo_to_descending_bridge_census.py`;
  `analysis/168_photo_to_descending_full_paths.py`;
  `analysis/169_photo_to_descending_fm_shared_banc.py`;
  `analysis/170_photo_to_descending_shared_full_paths.py`.
- **Plan:** `_plan/plan-2026-10-31-photo-to-descending.md`.

## Datasets and parameters

- DROCAT dataset versions: FAFB `flywire_FAFB_v783`, MCNS `male-cns:v1.0`,
  BANC `banc_v888`.
- Clock map: `data/clock_validated_32types/LabelMapper_clock_32types_FAFB-MCNS-BANC.json`
  (32 labels, 242/245/197). Read-only.
- Photo sources: FAFB/MCNS `R7 R8 R1-6 HBeyelet`; BANC `R7 R8` + the 11
  layer-2 types.
- DN targets: the kept `descending` census rows, seven families
  (`DN_other DNc DNd DNg DNge DNp DNpe`); exact native labels are prepared
  for the type-level drill-down.
- DROCAT type-pruned COMPLETE lane, ≥3 synapses, type-simple, top-1000 per
  pair, clock types ordinary intermediates. `--allow-clock-relays` is
  deliberately not passed (the targets are DNs).
- The 32 clock labels are auxiliary custom-mapping groups, so an interior
  clock bodyId keeps its canonical 32 label rather than a 21-type aggregate.

## Measured pivot

The first 3 % continuous family run reached only `descending_DNc`
(FAFB **301** paths / **226** clock-including; MCNS **1,961**
DNc+DNp; BANC **3,603** DNc). The type-level bridge preflight is
phantom-prone: a photo→clock path and a clock→DN path need not share a
clock bodyId. A continuous 1 % discovery with a 12-hop cap reaches **all
28** FAFB source→DN-family pairs (Lt 4–8). The lane therefore uses the
**1 % module-descending threshold as its base**; 3 % and 5 % are filtered
views of the stored 1 % paths. The 3 % root is retained as a diagnostic.

## Bridge preflight (read-only)

From the stored photo→clock 3 % and clock→DN 1 % tables:

| level | dataset | pairs | hop range | clock types |
| --- | --- | ---: | --- | ---: |
| family | FAFB | 28 | 4–8 | 11 |
| family | MCNS | 28 | 4–10 | 14 |
| family | BANC | 77 | 3–13 | 16 |
| type | FAFB | 1,728 | 4–13 | 11 |
| type | MCNS | 1,512 | 4–13 | 14 |
| type | BANC | 3,231 | 3–15 | 16 |

The preflight is scope evidence only; it is not a continuous-path result.

## Source population

| volume | photo bodyIds | DN family bodyIds |
| --- | ---: | ---: |
| FAFB | 11,201 | 1,293 |
| MCNS | 6,013 | 1,308 |
| BANC | 8,527 | 1,310 |

## Results

### FAFB 1 % direct production (complete)

- **23,486** paths across all **28** source→family pairs and all seven
  DN families; **1,423 clock-including (6.1 %)**.
- Clock-including by family: DNc 1,009; DNd 213; DNge 103; DNg 84; DNpe 9;
  DNp 4; DN_other 1.
- Threshold views of the FAFB clock-including set: **1 % 1,423**;
  **3 % 48 (DNc only)**; **5 % 8 (DNc only)**.
- Many pairs hit the top-1000 cap, so the clock-including fraction is
  cutoff-limited; the pair budget is in
  `1pct/tables/165_pair_budget_FAFB.csv`, the per-pair scope in
  `1pct/tables/165_scope_pairs_FAFB.csv`.
- **Full path topology:** the 1,423 clock-including paths with every relay
  node, **309 nodes / 771 edges** (340 BANC-supported):
  `1pct/figures/photo-to-descending_1pct_clock-including_full-paths.html`
  and `1pct/tables/full_paths_clock_including_{edges,nodes}.csv`. The
  all-path page (23,486 paths / 6,519 edges) was **not rendered**: too dense
  to read by user request; its topology is in the 3 %/all tables.
- **F/M shared bridge with BANC support:** the 316 FAFB+MCNS shared triples
  render as **131 edges / 24 nodes**; **15 edges** have segment-level BANC
  direct support (all clock→DNp/DNpe at ≥3; BANC has no direct R7/R8→clock
  edges, so source→clock edges are dashed). Every edge hover carries
  FAFB/MCNS composed paths and BANC direct weight/ratio/adj/NT; every node
  hover carries FAFB/MCNS incident paths and BANC direct support.
  Page: `clock_including_summary/figures/photo-to-descending_1pct_clock-including_bridge-summary_shared_banc.html`;
  tables: `clock_including_summary/tables/bridge_shared_banc_{edges,nodes}.csv`.

### 3 % diagnostic (retained)

- FAFB **301** paths (DNc only; **226 clock-including**).
- MCNS **1,961** (DNc 1,529 + DNp 432).
- BANC **3,603** (DNc only).
- No exact FAFB+MCNS full-path shared set at the family level; the
  clock→DN suffix also had zero exact matches. This is why the summary
  carries a bridge-triple unit.

### Type-level drill-down

- FAFB exact-type scope prepared: **1,880** source→type pairs, bounds
  5–9, all `validation_cap` (inherited family bounds). Not run at full
  scale.

### Cross-volume bridge census (stored legs)

- From the stored photo→clock 3 % and clock→DN 1 % productions:
  **1,122** `(source, first clock, DN family)` triples
  (per volume FAFB **316** / MCNS **352** / BANC **946**).
- **316** triples are present in both FAFB and MCNS (`shared_fm`);
  **158** are present in all three (`conserved_all`).
- Composed counts are `photo_paths × clock_paths`; they are an upper bound,
  not a continuous bodyId path. The FAFB 1 % direct table is the continuous
  check.
- Summary tables:
  `data/clock-paths-32types/photo-to-descending/clock_including_summary/tables/`
  (`clock_bridge_counts.csv`, `clock_bridge_shared.csv`,
  `bridge_triples_<ds>.csv`, FAFB path/usage/threshold tables).
- FAFB direct tables:
  `data/clock-paths-32types/photo-to-descending/1pct/tables/`
  (`clock_including_paths_FAFB.csv`, `clock_usage_FAFB.csv`,
  `dn_family_summary_FAFB.csv`, `thresholds_FAFB.csv` and the 3 %/5 %
  subsets). No `165_shared_*` table exists: exact F/M full paths are empty.
- Pages: full bridge summary (288 edges / 37 nodes), shared-only
  (131 / 24), conserved-only (105 / 22). The bridge page is a **collapsed
  graph**, not a path topology.

### MCNS/BANC 1 % direct productions

- **MCNS completed** on the common FAFB 5–9 hop scope: **13,302** paths,
  **16** source→family pairs, 4 DN targets, **904 clock-including**.
- **BANC 1 % direct was stopped** after ~50 min; its 3 % diagnostic is
  **3,603** DNc paths. BANC support on shared pages is the independent
  direct-edge finder, not a BANC path run.

### Top-2000 family follow-up (2026-11-01)

- FAFB **39,206** paths / **2,120 clock-including**; MCNS **22,303** /
  **1,322**; MCNS still 4 families (DNp, DNd, DN_other, DNc).
- **Exact shared top-3:** **2** FAFB+MCNS shared full paths (DNd), 9 edges /
  9 nodes, 8 BANC-supported. Page
  `2k/figures/photo-to-descending_2k_clock-including_shared_top3_full-paths.html`.
- **Shared clock-backbone top-3:** 17 backbones / **734 paths / 677 edges /
  333 nodes / 286 BANC-supported**; families **DNc, DNd, DNp, DN_other**
  (4/7). Page
  `2k/figures/photo-to-descending_2k_clock-including_shared-backbone_top3_full-paths.html`.
- **Why DNpe is missing at family level:** exact clock→DNpe edges exist
  (FAFB **19 edges / 6 types**; MCNS **10 / 2 types**, adjusted ratios
  2.0–7.2 %). The family label `descending_DNpe` aggregates them below the
  1 % pair-level prune; the MCNS pruned family graph has only
  `DNp→descending_DNpe` (1.076 %) and `descending_DNpe→descending_DNpe`
  (1.084 %), no clock→DNpe. Hence `candidate_walks=0` for all DNpe pairs and
  top-2000 cannot recover them.
- The exact-type DNpe pilot (`DNpe033`, `DNpe048`; 8 pairs/volume) is the
  targeted fix; it was paused while the family runs finished.
- Scripts: `165 --top-k 2000 --tag 2k` (family), `171` (top-3 selection),
  `174` (DNpe exact pilot).

### DNpe exact-type pilot result (2026-11-01)

- Targets `descending_DNpe::DNpe033` and `::DNpe048`; 4 sources; 8 pairs per
  volume, top-2000, 6–8 hop scope.
- FAFB **6,773 paths / 6,309 clock-including**; MCNS **6,006 / 5,466**;
  path lengths **3–7** (no pile-up at the 8-hop bound).
- **Exact shared top-3:** 24 paths / **31 edges / 20 nodes**, **15**
  BANC-supported; 12 paths per DNpe type, 6 per source.
- Page:
  `data/clock-paths-32types/photo-to-descending/2k_dnpe/figures/photo-to-descending_2k_dnpe_clock-including_shared_top3_full-paths.html`.
- This confirms the family-label prune diagnosis: exact targets recover the
  clock→DNpe edges; the family run had `candidate_walks=0`.
- Full exact-type expansion cost: DNpe all 65 types ≈ 224/208 pairs
  (estimated 4–8 h); all 470/479 types = 1,880/1,916 pairs (days). Stage by
  family; top-2000 and the 10/16 hop estimate.

### Exact F/M shared result and the path-level shared unit

- Exact FAFB+MCNS shared **clock-including full paths: 0**; exact shared
  clock→DN suffixes: **0**. The relays differ between volumes.
- The path-level shared unit is the **clock backbone** (same source,
  ordered clock sequence, DN family): **58 shared backbones**, **1,661
  FAFB/MCNS paths**, **857 edges / 349 nodes**, **369 BANC-supported
  edges**. Page:
  `1pct/figures/photo-to-descending_1pct_clock-including_shared-backbone_full-paths.html`;
  tables: `1pct/tables/shared_backbone_full_paths_{paths,edges,nodes}.csv`.
  This page is the **union** of both volumes' paths over those backbones,
  all relays included; it is not an exact-full-path shared set. Edge hover
  carries FAFB/MCNS/BANC; node hover carries FAFB/MCNS/BANC.

### Provenance

- DROCAT `5727693e040e49e83452dec99864406e3e469893`, branch `v4.5.0`,
  **`drocat_dirty: true`** (uncommitted vispath label-fit files). The numbers
  are working figures until DROCAT is committed and the run repeated.
  `provenance.json` is beside this record.

## Decisions and deviations

- **1 % base, not 3 %.** The 3 % continuous lane is limited to DNc (plus
  DNp in MCNS); the 1 % base is the module descending threshold and reaches
  all seven families. 3 %/5 % are filtered views.
- **Auxiliary clock labels.** The 32 clock labels are added to the custom
  mapping so interior clock nodes are canonical; targets remain the DN
  families.
- **Family-level primary.** The exact native DN type drill-down is prepared
  (`165 --level type`) but not run at full scale; the family summary is the
  delivered article-facing view.
- **BANC support** is direct edge finding at ≥3 synapses over the 32-label
  BANC roster; path support is not used.
- **Exact shared full paths are empty.** The photo prefix and non-clock
  relays differ between FAFB and MCNS even when the clock bridge does not.
  The cross-volume unit is therefore the bridge triple, not an exact F/M
  full path. Do not describe the bridge page as a shared path network.
- **Composed counts are not path counts.** The bridge census multiplies the
  stored leg counts; it is an upper bound. The FAFB direct table is the
  continuous evidence.

## Next steps

- Run the exact-type drill-down for the families with clock bridges
  (`165 --level type`; FAFB scope is prepared, 1,880 pairs, bounds 5–9).
- Re-run the BANC 1 % direct lane with a tighter scope/time budget if BANC
  path-level evidence (not just direct support) is required.
- Add the lane README/index/reproducibility entries (done in this run's
  edits; no commit was made).

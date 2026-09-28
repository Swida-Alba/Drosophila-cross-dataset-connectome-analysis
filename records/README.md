# Analysis Run Index

Runs whose **deliverable is current** live here, newest at the bottom. Process
runs — a measurement that fed a later one, a setup record, a re-render that was
replaced — move to `archive/<date>_<what-supersedes-it>/records/` under AGENTS.md
§3, so this folder never holds a stale result.

| Date | Folder | Question | Dataset | Status |
| ---- | ------ | -------- | ------- | ------ |
| 2026-09-27 | `2026-09-27_type_mapper-clock-profile-plate-full4/` | What does each of the 21 clock types look like in each volume — male-CNS – FAFB – BANC, each with its own outline hue, s-CPDN3 in A-D-B-C-E order? | `flywire_FAFB_v783` → `banc_v888`, `male-cns:v1.0` | Deck page 1 → `figures/`, **renders not quotable**: the compose ran at a clean head but the pixels came from a dirty one |
| 2026-09-27 | `2026-09-27_type_mapper-clock-population-pop1/` | What does the whole clock population look like in each volume at once, at the plate's scale? | same | Deck page 2 → `figures/`, same caveat |
| 2026-09-27 | `2026-09-27_type_mapper-banc-clock-sets-sets2/` | How does BANC's own `circadian_neuron` class (162) compare with the 198 FAFB's clock maps onto it? | `banc_v888` | Deck page 3 + 207-row membership export, **not quotable** (dirty tree) |
| 2026-09-28 | `2026-09-28_type_mapper-baseline/` | The mapper backend changed — did the claim sets move? | both | **No**: identical per type and per bodyId (242/204/198); only the export's provenance columns changed |
| 2026-09-28 | `2026-09-28_tmvev-ingest-tmvev-clock-matrix-20260928/` | What does bodyId-level validation say about the clock mapping, in all four modes and both volumes — now that the mapper and TM VEV changes have landed? | both | **8/8 on one `git_rev`**, ladder intact; the 1 auditor FAIL was first traced to a positional top-window cut and that tracing is **refuted** (2026-09-29): the four BANC cells ran against **four different stores** (`scanned_target_universe` 102,144→102,145, snapshot +2.09 MB), while MCNS's four share one store and came out byte-stable. `git_rev` is not the control — read `input_fingerprint` |
| 2026-09-28 | `2026-09-28_type_mapper-flow_network-20260928_113705/` | Through which bridge columns is a type in one release reachable from a type in another — the mapper's bridge vocabulary as one graph? | all five datasets | `figures/type_mapper-flow_network-20260928_113705.html` + siblings under `data/raw/type_mapping/bridges/`; the hand-made **edge list and viewer layout are versioned in `user_data/`** because this run is not regenerable from DROCAT. Uniform `weight = 1` → no flow quantity may be read off it. Not quotable (dirty tree) |
| 2026-09-28 | `2026-09-28_type_mapper-banc-only-clock-neurons-nine/` | Who are the nine BANC-annotated clock neurons the FAFB clock does not claim, and what do BOTH directions of the mapper say about them? | `banc_v888` ↔ `flywire_FAFB_v783` | table at `data/raw/type_mapping/banc_only_clock_neurons.csv` (9×24, force-added per §3); companion `per_type_reverse.csv` in this folder. Three distinct causes: **7 sit on unadopted (disclosure) flows** — all of `LMTe01` (4), `LTe71` (1), `CB3767` (2, BANC's whole population); **2 sit inside an adopted flow whose pool excludes their bodyId** — `CB3508` (15 of 16 claimed) and `l-LNv` (5 of 6; this one's `fafb_cell_type` is empty). Reverse direction proposes FAFB types for 3 of 5 (`APDN3`, `APDN3`, `s-CPDN3D`, agreeing with BANC's own `Sub Class`), is correctly silent for `CB3767` (FAFB has no such name in any vocabulary column), and is **wrongly silent for `l-LNv`** — the forward same-name pair exists but the reverse returns no flow even alone. Not quotable (dirty tree) |
| 2026-09-28 | `2026-09-28_type_mapper-mapping_graph-20260928_113626/` | What does the whole clock mapping look like as one graph across FAFB, male-CNS and BANC? | all three | `figures/type_mapper-mapping_graph-20260928_113626.html` — the panel's `mapping_graph_` export: **103 nodes (FAFB 21 / male-CNS 40 / BANC 42) over 87 edges** — plus its arranged layout in `user_data/` (gate: the HTML's embedded node ids equal the layout's 103 keys, no diff). **Drawn on the reach basis**: `docs/AUTO_TYPE_MAPPING.md:533` gives BANC claim `198(39 types)` vs reach `205(42 types)`, and those three reach-only types (LMTe01, LTe71, CB3767) are exactly 7 of the nine A−B neurons above. Never caption its type counts as claim counts. Not quotable (dirty tree) |
| 2026-09-28 | `2026-09-28_tmvev-scenes-relocated-20260928/` | Where did the 168 TM VEV scene folders go, and why were all 168 scene links in the ingested reports dead? | both | **Relocated into the repo**: each run's `visualization/` moved to `data/raw/.../TM VEV/<run>/visualization/` (4.65 GiB, git-ignored per §3) with a relative symlink left at the queue path. Gate: 168/168 `report.html` hrefs resolve in the repo copy *and* through the symlink; DROCAT's auditor still 8/8 on scene completeness, 399 PASS / 1 FAIL (I-3 unchanged). `relocation_manifest.json` is the index; the `_scenes_not_here.txt` files were **appended**, never rewritten |
| 2026-09-28 | `2026-09-28_type_mapper-cb4091-homolog-scene/` | A handed-over FAFB scene of 7 CB types / 44 neurons, labelled "CB4091 homolog candidates" — what is it, and does the label hold? | `flywire_FAFB_v783` | scene at `data/raw/type_mapping/FAFB-to-MCNS/TM VEV/plot-3d_…-CB4091_homolog_candidates/` (11.9 MB, git-ignored, per-file SHA-256 in `scene_manifest.json`). **The label does not hold:** `CB4091 → FAFB` returns 0 flows and those 7 types map to CB1379/CB1537/CB1789, so cite it as a hand-picked candidate set, never as mapper evidence. Move verified: 14 files in = 14 out, internal `canonical_page`/guide links still resolve |
| 2026-09-29 | `2026-09-29_type_mapper-cb4091-homologs-mcns-to-banc/` | The Find Homologs run behind the CB4091 question — 40 files adopted beside that scene | `male-cns:v1.0` → `banc_v888` | folder at `data/raw/type_mapping/FAFB-to-MCNS/TM VEV/homologs_MCNS_to_BANC_CB4091_20260928_235945/` (35 MB, ignored; SHA-256 per file in `homologs_manifest.json`). **The folder is MCNS → BANC, not → FAFB** — all 100 `type_level_results.csv` rows say `banc_v888`; top candidates CB1379 0.1929, SMP286 0.1821, CB1508 0.1594. It shares 4 type *names* with the FAFB scene (CB1379/CB1508/CB1537/CB2021) — same labels, different datasets, so not one candidate list. Move verified: 40 files in = 40 out, names and sizes identical |

Deliverables are not filed here: they live in `figures/` (newest only) and
`data/raw/` (exports, ignored except the force-added evidence).

## Archived process records

| Folder (under `archive/2026-09-26_records-trim/records/`) | Why it moved |
| --- | --- |
| `2026-09-26_bootstrap/` | Repo setup history; no data product. |
| `2026-09-26_clock-claim-set-vs-pool-union/` | The 198/204 claim-set correction; its rule is now AGENTS.md §9 and the live records cite the archive path. |
| `2026-09-26_clock-profile-groups/` | 03's group manifest summary; the manifest itself regenerates to `data/processed/`. |
| `2026-09-26_clock-profile-plates-full2/` | 04's render timings; the renders and the plate record carry them. |

Under `archive/2026-09-26_pre-full4/`: full3's plate record (replaced by full4's
recomposed columns and per-dataset mesh hues), full3's 63 renders and cropped
intermediates, and 04's full4 run manifest.

Under `archive/2026-09-26_pre-201736/data_raw/`: the `20260926_142514` mapping
exports and viewer HTMLs, replaced by the `201736` re-export that differs only in
`pool_coverage_basis` prose.

Under `archive/2026-09-27_pre-scpdn3-reorder/records/`: the first full4 plate record
(same renders, s-CPDN3 still alphabetical). Its 04 timings and mesh-tint probe table
describe renders that are still live.

Under `archive/2026-09-26_pre-full3/records/`: the full2 plate record (replaced by
full3's partitioned male-CNS column), 04's full3 run manifest, and 03's re-run
group summary. Earlier superseded artifacts (the full1 plate and renders, four
pilot stamps, the 2026-09-10 mapping CSVs and viewer HTMLs) are under
`archive/2026-09-26_pre-full2/`.

Under `archive/2026-09-27_pre-pop1/records/`: the single-column `pop-test2` probe record
from developing `07`, superseded by `pop1`.

Under `archive/2026-09-27_pre-sets2/records/`: the five-panel `sets1` record, replaced
when the A ∪ B union panel was added.

Under `archive/2026-09-28_pre-matrix2/records/`: the 09-27 matrix ingest record. Only six
cells had closed, and they spanned two `git_rev`s (`f8c2005` → `dcee2fb`) on a tree whose
morphology path a sibling session was editing mid-queue — which is what moved BANC's null
bar and backdrop sample. The 09-28 re-run holds one `git_rev` across all eight cells. Its
06 archive moves (the six superseded run folders) sit under
`archive/2026-09-28_pre-<run-stamp>/<HHMMSS>/data_raw/` and stay off git.

Under `archive/2026-09-28_pre-mapper-rerun/`: **nine generations** of mapping exports
(27 files per direction — 09-26 20:17 and 09-27 at 15:03, 15:21, 15:30 ×2, 15:41, 15:42,
21:59), the 09-26 baseline manifest they fed, and the two superseded baseline records
(09-26 and the 09-27 21:59 re-run). `01` never archived its outputs, which is how nine
generations accumulated; the folder is `data_raw/`-mirrored so it stays off git like the
live exports.

Under `archive/2026-09-28_records-trim/records/`: 03's process record from the 09-28
re-run — its numbers are carried in the baseline record above and the manifest
regenerates to `data/processed/`.


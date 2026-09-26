# Analysis Run Index

Runs whose **deliverable is current** live here, newest at the bottom. Process
runs — a measurement that fed a later one, a setup record, a re-render that was
replaced — move to `archive/<date>_<what-supersedes-it>/records/` under AGENTS.md
§3, so this folder never holds a stale result.

| Date | Folder | Question | Dataset | Status |
| ---- | ------ | -------- | ------- | ------ |
| 2026-09-26 | `2026-09-26_type_mapper-baseline/` | What does the type mapper say about the 242 FAFB clock neurons in BANC and male CNS? | `flywire_FAFB_v783` → `banc_v888`, `male-cns:v1.0` | Done, **not quotable** (DROCAT dirty) |
| 2026-09-27 | `2026-09-27_type_mapper-clock-profile-plate-full4/` | What does each of the 21 clock types look like in each volume — male-CNS – FAFB – BANC, each with its own outline hue, s-CPDN3 in A-D-B-C-E order? | same | Deck built → `figures/`, **renders not quotable**: the compose ran at a clean head but the pixels came from a dirty one |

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

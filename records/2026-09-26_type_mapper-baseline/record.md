# 2026-09-26 — type-mapping clock baseline

**Question:** for the article's source population (AGENTS.md §0: FAFB
`cell_type='circadian_clock'`, 242 neurons / 21 types), what does DROCAT's
cross-dataset type mapper produce against BANC v888 and male CNS v1.0, and how
does that compare with the 2026-09-10 snapshot already in `data/raw/`?

**Script:** `analysis/01_type_mapping_clock_baseline.py` — one
`_compute_type_mapping(['circadian_clock'], [FAFB, BANC, MCNS], 'exact')` call
(the panel's own module-level compute, so these are the UI's exports rather than
a re-implementation), then the panel's three writers per pair.
**Datasets:** `flywire_FAFB_v783` → `banc_v888`, `flywire_FAFB_v783` →
`male-cns:v1.0`. **Mode:** `exact`. **Stamp:** `20260926_142514`, shared by both
pairs as one session. **Compute:** 5.3 s for the whole three-dataset search
(`run_summary.json:compute_seconds`), warm — the mapper restored its derived
state from `neuron_indexes/type_mapper_snapshot_v2.pkl`, which had just been
refreshed at 14:13. No network or token path is reachable from the mapper;
everything read from `neuron_indexes/` and `datasets/`.

## Results

| Pair | Rows | Source types | Target types | Pool-column bodyIds, source | Pool-column bodyIds, target | `mapping_status` | `relationship` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| FAFB→BANC | 44 | 21 | 42 | **242** | 207 | 15 `mapped`, 29 `valid_split_evidence` | 28 1-to-N, 12 1-to-1, 4 N-to-N |
| FAFB→MCNS | 43 | 21 | 40 | **242** | 219 | 11 `mapped`, 32 `evidence_only` | 29 1-to-N, 9 1-to-1, 3 N-to-N, 2 N-to-1 |

Both directions reach **all 242** clock neurons *in the returned pools*, and
those bodyId figures are disclosure-inclusive unions over every row — **not the
claim set**. The set the Type Mapping panel shows is **198 (BANC) / 204 (MCNS)**
target neurons, and MCNS claims only **212 of the 242** source neurons (30 out-map
members of in-map types) where BANC claims all 242;
`analysis/02_clock_claim_set_bodyids.py` recomputes both, with the breakdown in
`archive/2026-09-26_records-trim/records/2026-09-26_clock-claim-set-vs-pool-union/`.
Read "242 → 207 / 219" as "every
source neuron appears somewhere in the pools", never as "the mapping asserts these
neurons". The 219 is DROCAT's own pinned mapped-target count via
`mapped_type_targets()` (`docs/AUTO_TYPE_MAPPING.md:305-312`), so the run does
reproduce the app's figure — for a larger question than what the decision claims.

**Rows are (source type, target type) pairs, not neurons** — 44 and 43 must never
be quoted as "mapped types". The `source_neurons` / `target_neurons` columns are
per-row and over-count across rows (their sums are 887/230 and 795/235); the
bodyId figures need their basis named, and the claim set lives in `02_`.

## Against the 2026-09-10 snapshot

**`FAFB→MCNS` is byte-identical**: `sha256 = cbab9a14…dbbf18` for both the
2026-09-10 and the 2026-09-26 table, so 16 days of mapper drift — including the
`flow_is_claimed` adoption change — moved the male-CNS mapping not at all. That
makes the BANC movement below a targeted difference rather than general churn.

Same 44 pairs on BANC, no pair added or dropped. `selected_bridge`,
`selected_bridge_rank`, `relationship`, `source_neurons` and `target_neurons`
are **identical on all 44 rows**. Exactly three rows changed, all one source
type (which is why the two BANC hashes differ while every other field matches):

| Pair | 2026-09-10 | 2026-09-26 |
| --- | --- | --- |
| `APDN3 → APDN3` | `valid_split_evidence` | `mapped` |
| `APDN3 → LMTe01` | `valid_split_evidence` | `mapped` |
| `APDN3 → LTe71` | `valid_split_evidence` | `mapped` |

So DROCAT now **asserts** the APDN3 split that in September it only offered as
evidence — the pool that reaches `LMTe01`/`LTe71`. Cause is not established by
this run; the candidates are the 12 mapper commits since 2026-09-10, among them
the `flow_is_claimed` same-name-first adoption change (DROCAT's own docs pin the
circadian claim set at 204 bodyIds after it, against 198/205 before). What is
established is the shape of the change: **three APDN3 rows and nothing else**, on
a run whose male-CNS counterpart did not move by a single byte — so if the article
quotes the APDN3 pool as an asserted mapping, it must cite this 2026-09-26 run,
not any artifact made before 2026-09-10.

## Provenance caveat — this baseline is not quotable yet

`provenance.json` records `drocat_sha: d7da979`, **`drocat_dirty: true`**, and the
dirty set includes the two modules that *produce* these files
(`src/comparison/mapping_visualization.py`, `ui/components/type_mapping_panel.py`).
Per AGENTS.md §5 these are working figures. To make them quotable: land DROCAT's
outstanding work, re-run `01_` (~35 s), and re-diff — the folder name carries the
stamp, so the clean run lands beside this one rather than overwriting it.

## Artifacts

`data/raw/type_mapping/FAFB-to-{BANC,MCNS}/type_mapper_results/`, files stamped
`20260926_142514`:

| File | Bytes | In git |
| --- | --- | --- |
| `mapping_flywire_FAFB_v783_banc_v888_…csv` | 72,964 | yes (force-added, §3) |
| `mapping_flywire_FAFB_v783_male-cns_v1.0_…csv` | 53,083 | yes (force-added, §3) |
| `mapping_network_type_{banc_v888,male-cns_v1.0}_…html` | 404,222 / 405,776 | no |
| `mapping_network_linker_{banc_v888,male-cns_v1.0}_…html` | 464,970 / 473,652 | no |

The linker HTML differs from the 2026-09-10 pair in more than content: the page
title is now the pair-specific "Standardized bridge linkers …" form, where the
old files carry the generic "Neural Pathway Network - Selected Paths".

## Decisions and next steps

1. `data/raw/type_mapping/` was reorganized into `FAFB-to-BANC/` and
   `FAFB-to-MCNS/`, each with `type_mapper_results/` and an empty `TM VEV/`
   folder for the bodyId-level validation runs; the 2026-09-10 files moved into
   `type_mapper_results/` beside this run so the two snapshots sit together.
2. Next: TM VEV over these same mappings into the `TM VEV/` folders. Budget it —
   `scripts/RunMappingValidation.py` on `circadian_clock` is ~2,220 s per
   direction (DROCAT's own pipeline doc), so ~75 min for the pair, and its
   `--label` should carry the `rNN` convention.
3. A cold mapper build costs more than this warm 5.3 s — DROCAT's own source
   comment puts a cold rebuild at ~7 s of row work vs ~1.5 s restored from the
   snapshot, and the panel tells users to expect "a minute or two" on the first
   search — but neither figure was measured here, so treat cold cost as unknown
   until timed. Note the side effect either way: a cold build **rewrites**
   `neuron_indexes/type_mapper_snapshot_v2.pkl` inside DROCAT (gitignored there),
   so an article run can touch DROCAT state without editing DROCAT code.

## Addendum, 20:17 — re-exported under the producer prefix

01 was re-run while renaming artifacts to `type_mapper-` names, producing stamp
`20260926_201736`. Compared column by column against the `142514` export this
record was written from: **every semantic column is identical** in both directions
(`mapping_status`, `relationship`, `selected_bridge`, `selected_linker_values`,
`source_body_ids`, `target_body_ids`, and both neuron counts). The only change is
the `pool_coverage_basis` prose, which in the earlier stamp appended a "source side
from another supported chain: …" clause. So the mapping did not move, and the plate
and group manifest are unaffected. Per §3 the `142514` CSVs and their viewer HTMLs
moved to `archive/2026-09-26_pre-201736/data_raw/`, leaving one stamp live.

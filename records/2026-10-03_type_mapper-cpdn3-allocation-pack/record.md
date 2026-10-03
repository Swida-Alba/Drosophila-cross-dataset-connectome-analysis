# The `CB4091_SMP217_map_back_FAFB` pack — one folder, one mapping CSV, its evidence beside it

**Date** 2026-10-03 · **Script** `analysis/25_pack_cpdn3_allocation.py`
**Asked for:** "pack these data to one single folder named `CB4091_SMP217_map_back_FAFB/` with a csv of
the mapping results with evidences." — then, on the six loose
`data/processed/type_mapper-cpdn3-allocation-*` folders: "are these file yours? if so, pack them too."
**Output** `data/processed/CB4091_SMP217_map_back_FAFB/` — 71 files, 3.5 MB, and now the only place
`24`'s outputs live.

## Consolidation

`24` wrote six processed folders during this session; `25` folded them in rather than leaving them
beside the pack.

| folder | what it was | where it went |
| --- | --- | --- |
| `…-cpdn3_AtoE` | the published five-letter reading | **relocated** into `runs/AtoE/` (its `allocation.csv` hash is in `pack_manifest.json`) |
| `…-cpdn3_AtoD` | the published four-letter sensitivity | **relocated** into `runs/AtoD/` |
| `…-cpdn3_26b` | the 144-neuron morphology pair matrix + seeded null baselines (what `--skip-morph` re-reads) | copied into `runs/morph_pair_cache_cpdn3_26b/`, and its original is **also** in `archive/…_superseded-cpdn3-scratch/203920/data/processed/` — an earlier `25` pass archived it before the relocation policy settled. Two copies of the same bytes with the pack as the live one; `pack_manifest.json → scratch_now_in_archive` names the archive entry so this is not a silent duplicate |
| `…-evidenceonly` | the evidence-only dry path | **archived** — `archive/2026-10-03_superseded-cpdn3-scratch/203920/data/processed/…` |
| `…-cpdn3_26` | the first allocation, before `nblast` was excluded | **archived**, same path |
| `…-cpdn3_26c` | the count-weighted aggregation whose error is the allocation record's §7 | **archived**, same path |

Relocated ≠ archived: the three live outputs were *copied then vacated* so one folder is the whole
story, and no live file sits beside its own copy (§3). The three superseded passes keep their mirrored
path under `archive/`, which the `archive/**/data/` rule added today keeps off git. Nothing was
deleted. `25` is idempotent because it resolves its inputs in order — `data/processed/`, then the
pack's own `runs/`, then the scratch archive — so a second run reads the pack it made and reproduces
the same 26 rows and the same census.

`records/2026-10-03_clock-profile-groups/` — `03`'s process record from the same re-baseline — went to
`archive/2026-10-03_records-trim/records/` with its two predecessors, for the same reason: the group
manifest regenerates to `data/processed/` and its numbers are carried by the live 15/16 records.

## What it contains

| file | what it is |
| --- | --- |
| `CB4091_SMP217_to_FAFB_sCPDN3_mapping.csv` | **the deliverable.** 26 rows × 35 columns, one row per neuron: the allocation, its grade, the pooled log-likelihood margin, each of the five independent instruments' votes, the FAFB-facing and male-CNS-facing evidence columns, the morphology scores per letter with their null shares, the rival letters, any non-clock top match, the counter-evidence sentence, and an `adopt`/`adopt_reason` pair |
| `README.md` | how far a call may be read: the frame conflict, the precision table, the excluded `nblast`, the corrected aggregation, and the fallback rule that makes `vote_tmvev_*` differ from `tmvev_primary_source_type` on two rows |
| `mapping_evidence/` | the 13 instrument tables from `24`, duplicated for both candidate-set readings (`*_AtoD.csv`) — precision, pooled calibration, connectivity calls/cells, morphology by type + calibration + likelihood, coherence per type, TM VEV evidence for both generations, and the `CB*` detail |
| `pack_manifest.json` | 69 sha-256 digests over the pack's 85 files (mapping CSV + 26 evidence tables + 42 collected run files) — **corrected 2026-10-04**: this row first said "every file's sha-256", which the manifest does not do, since the scene's 14 files verify against the 09-28 manifest and neither the README nor the manifest hashes itself; see `records/2026-10-04_type_mapper-cpdn3-allocation-pack/record.md`. The three collected run folders with their `allocation.csv` hashes, the 245-table hash, the gates re-checked while packing, and the run's `provenance.json` copy |

## Mapping result (unchanged by packing)

| male-CNS type | neurons | FAFB allocation | `adopt` |
| --- | --- | --- | --- |
| `SMP217` | 6 | `s-CPDN3A` — all six (3 unanimous 5/5, 3 majority 4/5; margin 109–117 in the A–E reading, all six unanimous in A–D) | **ready** (6) |
| `CB4091` | 20 | `s-CPDN3D` 15 · `s-CPDN3B` 5 · **`s-CPDN3C` 0** | **hold** (20) |

## Two checks the pack adds, rather than trusting its inputs

- **Byte equality.** `fafb_allocated` was compared row by row with
  `type_mapper-cpdn3-allocation-cpdn3_AtoE/allocation.csv`'s `allocated` — all 26 equal — so the pack
  cannot quietly disagree with the run it came from, and `pack_manifest.json` carries both folders'
  `allocation.csv` sha-256 for the same reason.
- **The refusals in `check()`.** 26 rows and the `CB4091 20 / SMP217 6` census; every allocation inside
  AGENTS.md §0's 21 clock types or blank; **no `CB*` may reach `fafb_allocated`** (only
  `non_clock_top_match`); no duplicate bodyId; no empty `bodyId`/`fafb_allocated`/`grade`. `25` computes
  nothing, so a failure here means a corrupted input, not a re-derivation.

## The one thing a reader must not miss

The two reference frames disagree **systematically**, and the pack keeps both visible instead of
resolving them: everything measured against FAFB's own annotated s-CPDN3 neurons answers **C** (TM VEV
13/20, cross-dataset morphology 12/20), everything measured inside male-CNS against the claimed blocks
answers **D** (14/26) and never once C. The precision table in `README.md` is what makes D the recorded
answer — internal D answers are 0.80–0.94 right, internal C answers 0.66–0.69, because a known
s-CPDN3D control is answered C ~44 % of the time. That is a reason to record D **with the caveat**, not
a reason to mark it adopted, which is why all 20 CB4091 rows say `hold`.

## Status

DROCAT `c50233e` **dirty** — inherited from `24`, recorded in `pack_manifest.json`. No claim set moved:
the 26 stay `route_added` in the 245 table, male-CNS claims stay **204**. 3.5 MB of text tables and
run outputs, so
§3's force-add exception applies if this pack is to be versioned — not done here, because the working
index already holds this session's 250-file tree move and a commit should be its own decision.

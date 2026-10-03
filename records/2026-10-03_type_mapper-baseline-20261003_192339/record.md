# `01` re-run in curated mode on the current head — and it reproduces the 10-02 basis byte-for-byte

**Date** 2026-10-03 · **Script** `analysis/01_type_mapping_clock_baseline.py --scope curated`
**Datasets** source `flywire_FAFB_v783`; targets `banc_v888`, `male-cns:v1.0`; mode `exact`
**Exports** `mapping_flywire_FAFB_v783_{banc_v888,male-cns_v1.0}_curated_20261003_192339.{csv,html}`
in `data/type_mapping/FAFB-to-{BANC,MCNS}/type_mapper_results/` (+ the two bridge graphs)

## Question

"Update the type mapper results with curated mode of the current type mapper." Said another way:
does today's mapper still say what the published basis says, on the same route scope?

## Answer

**Yes, to the byte.** Computed both targets in one call (`curated: computed 2 target(s) in 4.3 s`):

| | flows | claimed flows | claim set (target / source) | `target_body_ids` union | rows / target types |
| --- | --- | --- | --- | --- | --- |
| FAFB→BANC | 42 | 39 | **198** / 223 | **207** | 42 / 42 |
| FAFB→MCNS | 43 | 43 | **204** / 212 | **219** | 43 / 40 |

Against the pinned `…_curated_20261002_234058.csv` in the same folder: **identical SHA-256**, same
row count, same pair set (`source_type → target_type` symmetric difference 0), and across every
shared pair **0 columns differ cell-for-cell**. The 10-02 export is not superseded by a change — it
is superseded by a *confirmation*, which is why `15`'s pin could move without moving a number.

`01`'s own printed "pool union" (205 / 204) is a **narrower basis** than the CSV column union
(207 / 219): it is the pair-flow pool union including disclosure, which is §9's `205 / 204` line.
Both are in this record because the two numbers differ by 2 and 15 and a reader who mixes them will
think the mapper moved. It did not.

## Provenance, and the one dirty file worth naming

`provenance.json`: DROCAT `c50233e`, **`drocat_dirty: true`** — 5 entries
(`src/coana.py`, `src/comparison/comparison_analyzer.py`, `src/type_level_refill.py`,
2 tests), a sibling session mid-edit.

One of those five is on the mapper's **import graph**, so §8's "none of them is on the import path"
form does not apply here and the claim has to be narrower. Measured by module load, not by reading
the diff: importing `ui.components.type_mapping_panel._compute_type_mapping` loads
`comparison.comparison_analyzer` (and does **not** load `coana` or `type_level_refill`). The sibling's
only hunk in that file is a 5-line deletion inside
`ComparisonAnalyzer._run_multi_threshold_replay` (line 3928) — the connection-ratio replay guard —
and the mapper never reaches it: `inspect.getsource(_compute_type_mapping)` does not mention
`ComparisonAnalyzer`, and `cross_dataset_type_mapper` does not import it. So the run's code path is
`c50233e`-equivalent even though the flag says dirty. §5 still grades it dirty, because the rule
refuses to grade *which* files are dirty — and the byte-identity to the 10-02 export is the stronger
evidence: a change on the mapper's path would have shown up as a differing cell.

## Decisions

1. `15`'s two pins move to `…_curated_20261003_192339.csv` (see its comment block). The published
   basis is now named by today's head, and the tables it feeds are unchanged.
2. `08`/`13` needed no re-run: their `curated_export()` takes the newest non-`_full_` file, which is
   now today's, and today's is byte-identical to the one deck pages 3–4 were read from.
3. The **unlabelled 09-28 generation stays** (`mapping_*_20260928_005147.csv`, pinned by `12`) — two
   generations on disk remains §3's deliberate exception, and no pre-10-02 number moves.

## Next

Re-running `01 --scope curated` on a committed head is 4.3 s of compute and would flip the flag to
false honestly — but it can only reproduce what this record already proves. A clean-head run is worth
doing when the deck's *pixels* are next re-rendered, so one commit certifies both.

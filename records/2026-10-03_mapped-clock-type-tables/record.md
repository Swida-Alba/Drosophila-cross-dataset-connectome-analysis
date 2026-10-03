# `15` on the 2026-10-03 curated pin — pair tables re-derived, hashes unchanged

**Date** 2026-10-03 · **Script** `analysis/15_mapped_clock_type_tables.py --stamp 20261003_curated_head`
**Inputs** `data/type_mapping/FAFB-to-{BANC,MCNS}/type_mapper_results/mapping_*_curated_20261003_192339.csv`
(the new pin) + `data/processed/type_mapper-clock_profile_groups.json` (`03`, re-run first)
**Outputs** `data/clock_mapped/{fafb_clock_to_banc_v888.csv, fafb_clock_to_mcns_v1_0.csv}` — **unchanged**

## Why this ran at all

`15` pins an export by name, and the pin was moved to today's curated generation (the reason is in
`2026-10-03_type_mapper-baseline-20261003_192339/`). A pin change is a claim about the published
basis, so it gets a run and a digest comparison rather than an argument.

## Census

| direction | pairs | claimed | `03` agreement | pool union | pair derivation |
| --- | --- | --- | --- | --- | --- |
| FAFB→BANC | 42 | **198** | True | **207** | `valid_split_evidence` 27 · `mapped` 15 |
| FAFB→MCNS | 43 | **204** | True | **219** | `evidence_only` 32 · `mapped` 11 |

**139** of BANC's 198 and **152** of male-CNS's 204 claimed neurons sit on rows whose derivation
label is not `mapped` — the finding of the 10-02 record, reproduced unchanged, and the reason
adoption comes from `03`'s claim set and never from `mapping_status` (§9).

## Digest gate

Both output files were hashed before the run and after (`shasum -a 256 -c`):

```
data/clock_mapped/fafb_clock_to_banc_v888.csv: OK   576669876433cbed…
data/clock_mapped/fafb_clock_to_mcns_v1_0.csv: OK   1d3af4e5626fcd23…   (since ecc8d0b8… / 4e5b85fa…, see below)
```

So the re-pin is invisible in the tables — which is exactly what "byte-identical export" has to
imply, and the first place a divergence would have appeared.

## Re-run once more for the folder rename (`--stamp 20261003_rename_check`)

`data/mapped_clock/` became `data/clock_mapped/` later the same day
(`2026-10-03_type-mapping-tree-relocated/`), so `15` ran again to prove the new path is the live one
rather than a directory the sweep happened to write into. **Same two digests, unchanged a third time**
(`57666987…`, `1d3af4e5…`), same census, `claim_basis_matches_03: true` on both directions. The
manifest now carries that stamp; the section above documents the `20261003_curated_head` pass.

## Grading

DROCAT `c50233e` dirty (`provenance.json`), though `15` re-queries nothing: it reads `01`'s committed
CSV and `03`'s manifest. §5 grades the flag, and §8's note in the baseline record explains why the
dirty set does not reach this number either way.

## Re-run with the all-valid columns (`--stamp 20261003_double_claim`)

Both tables gained `valid_target_neurons` / `valid_target_body_ids`, and both digests moved while
every published count stayed:

```
data/clock_mapped/fafb_clock_to_banc_v888.csv   576669876433cbed… -> ecc8d0b8da9f9741…
data/clock_mapped/fafb_clock_to_mcns_v1_0.csv   1d3af4e5626fcd23… -> 4e5b85fa0818828c…
```

42 and 43 pairs, 198 claimed / 207 pool and 204 / 219, `claim_basis_matches_03: true` both sides, and
the same 139 / 152 claimed neurons on rows not labelled `mapped` — the new columns add a reading of
the export, they re-decide nothing in it. The gate this run adds is the one `16` depends on: male-CNS's
neurons named validly by two FAFB source types — 11901, 12254, 124307, 13531, 14633, 42274, 94735 —
must equal `03`'s curated-override roster exactly, and they do
(`double_claims_match_03_override: true`); BANC's is empty, matching its zero-ambiguity census. Why
the column was needed is written up in `2026-10-03_type_mapper-double-claim-column/`.

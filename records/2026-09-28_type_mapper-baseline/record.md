# 2026-09-28 — type mapper re-run after the backend change: claim sets unchanged

**Asked for:** re-run the `circadian_clock` mapping into both
`type_mapper_results/` folders to replace the existing data (archiving it), then check
whether the mapped neurons changed **per type and per bodyId, not by totals** — and
re-run the figures only if they did.

**Command:** `python analysis/01_type_mapping_clock_baseline.py` (interpreter
`envs/drocat-4.5.0/bin/python`), then `python analysis/03_clock_profile_groups.py` to
re-derive the claim sets through the panel's own rule (`flow_is_claimed` +
`mapping_pool_key`), then a per-bodyId diff against the saved baseline manifest.

## Answer: the mapped neurons did not change

Every one of the 21 types has the **same exact bodyId set** in all three columns —
FAFB members, male-CNS claims, BANC claims. Computed as set differences per type, not as
totals:

| Column | old | new | types with any added or removed bodyId |
| --- | --- | --- | --- |
| `fafb_bodyIds` | 242 | 242 | **0** |
| `FAFB-to-MCNS` | 204 | 204 | **0** |
| `FAFB-to-BANC` | 198 | 198 | **0** |

`03`'s own invariants still hold on the new backend: `per_group_sum == claim_set_union`
for both directions (204, 198), `groups_disjoint: true`, no empty groups, and the curated
male-CNS override still verifies — `curated_is_best: true` under jaccard,
weighted-jaccard **and** cosine for the four `5thsLNv/LNd6` neurons, and
`42274 / 94735 / 124307` still best-match `s-CPDN3D`.

Stronger than the manifest diff: rebuilding `08`'s 207-row membership table from the
**new** export produced a file **identical to the sets2 one** (`DataFrame.equals`, all 13
columns), so the figure on deck page 3 and the plate behind it need no re-render.

## What DID change — the export's provenance columns, not its membership

BANC (44 rows, same 44 flow keys):

| Column | Rows | What moved |
| --- | --- | --- |
| `mapping_origin` | 44 | `mapped` → `cross-dataset cell type` (vocabulary) |
| `selected_bridge`, `bridge_columns`, `selected_linker_values`, `selected_linker_canonical_values`, `valid_bridge_count` | 36 | the selected bridge now names **both** columns — `additional_type(s); fafb_cell_type` where it said `fafb_cell_type` — and `valid_bridge_count` 2 → 1 |
| `pool_coverage_basis` | 36 | `selected: full population / linker rows` → `selected: **linker rows** / linker rows` |
| `source_pool`, `all_valid_source_pool`, `all_valid_source_body_ids` | 28–29 | narrowed accordingly, e.g. `APDN3→LMTe01` **12 → 4**, and its coverage `12 of 12 (100 %)` → `4 of 12 (33.3 %)` |
| `coverage_overlap` | 36 | e.g. `source 2; target 2` → `source 0; target 0` |
| `all_valid_target_pool`, `all_valid_target_body_ids` | **1** | `s-CPDN3D→CB3508` **16 → 15** — the only target-side pool change in the pair |

male-CNS (43 rows, same keys): **only** `mapping_origin` (`mapped` → `crosswalk`). Nothing
else differs.

So the change is in **how the bridge justifies itself**, not in what it claims: the source
pool is now row-evidence-narrowed instead of the whole type population, which is exactly
§3's per-side basis rule tightening, and it moves the coverage *percentages* while
leaving the adopted `target_body_ids` untouched. The one target-side pool move
(`CB3508` 16→15) is in an **all-valid** column, which is disclosure, not the claim set —
`target_body_ids` for that flow is unchanged, which is why the 198 survives.

## Files

- New exports (stamp `20260928_005147`): `data/raw/type_mapping/FAFB-to-{BANC,MCNS}/type_mapper_results/mapping_*_20260928_005147.{csv,html}`.
- **Archived:** all nine previous generations (09-26 20:17 and 09-27 at 15:03, 15:21,
  15:30 ×2, 15:41, 15:42, 21:59) — 27 files per folder — to
  `archive/2026-09-28_pre-mapper-rerun/data_raw/type_mapping/…`, with the baseline
  manifest beside them as `processed/type_mapper-clock_profile_groups.20260926.json`.
  `01` had never archived anything, which is how nine generations accumulated; the
  newest-only rule (§3) is now satisfied by hand and the folders hold one generation
  plus their `README.md`.
- `data/processed/type_mapper-clock_profile_groups.json` rewritten at 00:52:23.

## A latent bug this exposed, and fixed

`08` resolved its flow attribution from a **hardcoded** CSV name
(`…_20260926_201736.csv`) behind an `if f.is_file()` guard. Archiving that file would
have made `08` silently emit an empty `claiming_flows` column on its next run. It now
takes the newest `mapping_flywire_FAFB_v783_banc_v888_*.csv` and **exits** if none exists.
Verified by rebuilding the membership table from the new export: identical.

## Provenance

`drocat_sha: 8bd99e6`, **`drocat_dirty: true`** — the head has moved five times since
this session began (`f8c2005 → dcee2fb → e0b148b → a63a9ab → 8bd99e6`) with the type
mapper, TM VEV and morphology code all being edited underneath. The claim-set numbers
here are reproducible on the current tree; they are not yet tied to a commit (§5).

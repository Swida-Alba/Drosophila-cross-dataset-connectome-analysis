# 2026-10-27 — BANC type-32, class-preserving revision

## Question

Correct the BANC type-32 update so the **validated 198 class assignment is
kept**: DN1pC and DN1pD (and every other non-DN3 class) stay as validated, and
only validated DN3 cells are reassigned among the s-CPDN3 groups by the type
mapper.

## Method

`198_banc_type32_mapper.py` (revised):

- if a BANC cell's validated `type31` is **non-DN3**, it keeps that type
  exactly; the mapper cannot move it into a DN3 group;
- if the validated type is s-CPDN3 (DN3), the BANC native type is bridged to
  the working 32-type MCNS/FAFB annotation (MCNS `type` + `flywireType`;
  FAFB `type` + alternative types);
- the DN3 cell takes the majority working group, requiring ≥2/3 support; ties
  and weaker majorities keep the current BANC label; no-link types keep the
  settled mapper type.

Connectivity is recomputed only as a reference column.

## Result

**17 cells change, all within DN3**:

| native type | DN3 cells | old → new | support | non-DN3 kept |
|---|---:|---|---:|---:|
| CB3508 | 14 | cd2 → **d3** | 13/13 | 1 (DN1pC) |
| CB3767 | 2 | d1 → **c1** | 4/4 | 0 |
| CB2568 | 1 | c1 → **cd2** | 6/8 | 1 (DN1pD) |
| CB1709 | 0 | stays c1 | 12/12 | 1 (DN1pD) |

The validated non-DN3 cells are unchanged: DN1pC 4, DN1pD 8, all other
non-DN3 types unchanged. The global class split remains **115 DN3 / 83
non-DN3** (198 total).

BANC counts after the revision:

| type | before | after |
|---|---:|---:|
| s-CPDN3c1 | 8 | **9** |
| s-CPDN3cd2 | 21 | **8** |
| s-CPDN3d3 | 0 | **14** |
| s-CPDN3d1 | 9 | **7** |
| DN1pC | 4 | 4 |
| DN1pD | 8 | 8 |

All other types are unchanged; all 32 types are represented.

Ambiguous native types kept at their current label:

- **CB3612** — d3 6/10 (<2/3), stayed cd2;
- **CB3764** — cd1 2/3, stayed cd1.

## Connectivity reference

Best-connectivity-group agreement with the mapper: **133/196 scored cells
(67.9%)**. For s-CPDN3 it remains low — d3 4/14, cd1 0/11, a2 0/3, b1 8/13,
cd2 6/8 — and is reported only, never used for assignment.

## Files

- `type32_banc/BANC_validated_198_type32.csv` — full 198-cell table with
  `type32`, old `type31`, validated class, mapper rule, connectivity reference.
- `BANC_type32_counts.csv`, `BANC_mapper_rules.csv`,
  `BANC_mapper_changes.csv`, `BANC_connectivity_reference.csv`.
- `LabelMapper_clock_32types_working.csv` — 32-type working map
  (FAFB 242 / MCNS 245 / BANC 198).
- Figure: `figures/cd2_d1_regrouping/BANC_type32_mapper_update.png/svg`.
- Script: `198_banc_type32_mapper.py`.

## Gates — all green

- 198 BANC cells; 115 DN3 / 83 non-DN3 preserved.
- 17 changed cells, all DN3; BANC d3 = 14.
- Non-DN3 CB3508/CB2568/CB1709 cells kept at DN1pC/DN1pD.
- Majority threshold 2/3; CB3612 (6/10) kept cd2, CB3764 (2/3) kept cd1.
- 32-type working LabelMapper sums 242 / 245 / 198.
- Connectivity reference 133/196; one matrix-absent cell
  (`720575941487532610`) has a blank reference.

## Caveats

- This revision supersedes `2026-10-27_type_mapper-banc-type32/` (which moved
  20 cells, including three non-DN3 cells). The old record remains historical.
- The bridge is native-type level and many-to-one, not a bodyId homolog call.
- BANC d3 = 14 versus MCNS/FAFB 10/11; the mapper is authoritative and no
  count/connectivity balancing was applied.
- Working type-32 only; the canonical 31-type BANC table, decks and heatmaps
  are unchanged.

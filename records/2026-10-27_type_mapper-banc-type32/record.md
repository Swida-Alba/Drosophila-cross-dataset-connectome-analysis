# 2026-10-27 — BANC type-32 assignment from the type mapper

## Question

Update BANC to the 32-type working clock taxonomy using the **type mapper**.
BANC connectivity is considered unreliable and is shown for reference only.

## Method

`198_banc_type32_mapper.py` does **not** use BANC connectivity to assign
categories. Each BANC neuron keeps its BANC native type; that native type is
bridged through the mapper to the current working 32-type MCNS/FAFB annotation:

- MCNS: `type` + `flywireType` tokens;
- FAFB: `type` + `alternative_type(s)`.

A BANC native type takes the majority working group of the linked MCNS/FAFB
cells. A majority below **2/3** is not accepted: the current BANC label is
kept and the native type is flagged as ambiguous. Native types with no link
keep their settled mapper type.

Connectivity is computed **afterwards only as a reference**: mean combined
bodyId S to every type-32 group, the best group, the mapper-group score, and
whether the two agree. It never changes an assignment.

## Result

**20 cells change**:

| BANC native type | cells | old → new | rule |
|---|---:|---|---|
| CB3508 | 15 | cd2 (14) / DN1pC (1) → **d3** | 13/13 |
| CB3767 | 2 | d1 → **c1** | 4/4 |
| CB2568 | 2 | c1 (1) / DN1pD (1) → **cd2** | 6/8 |
| CB1709 | 1 | DN1pD → **c1** | 12/12 |

Three of the 20 were previously labelled as non-DN3 (CB3508→DN1pC,
CB2568→DN1pD, CB1709→DN1pD); the mapper places them in s-CPDN3 groups.

Ambiguous native types kept at their current label:

- **CB3612** — d3 6/10 (<2/3), stayed cd2;
- **CB3764** — cd1 2/3, stayed cd1.

BANC type-32 counts (all 32 types are represented):

| type | before | after |
|---|---:|---:|
| s-CPDN3a1 | 28 | 28 |
| s-CPDN3a2 | 3 | 3 |
| s-CPDN3ab1 | 3 | 3 |
| s-CPDN3b1 | 13 | 13 |
| s-CPDN3bd1 | 3 | 3 |
| s-CPDN3c1 | 8 | **10** |
| s-CPDN3cd1 | 11 | 11 |
| s-CPDN3cd2 | 21 | **9** |
| **s-CPDN3d3** | **0** | **15** |
| s-CPDN3d1 | 9 | **7** |
| s-CPDN3d2 | 1 | 1 |
| s-CPDN3e1 | 7 | 7 |
| s-CPDN3e2 | 8 | 8 |
| DN1pC | 4 | 3 |
| DN1pD | 8 | 6 |

All other non-DN3 types are unchanged.

Connectivity reference agrees with the mapper for **128/196 scored cells
(65.3%)**. For s-CPDN3 cells it is much lower — d3 **2/15**, cd1 **0/11**,
a2 **0/3**, c1 5/9, cd2 6/9 — which is consistent with not using BANC
connectivity for assignment. The mapper-group score and best connectivity
group are in `BANC_connectivity_reference.csv`.

## Files

- `type32_banc/BANC_validated_198_type32.csv` — full 198-cell BANC table with
  `type32`, old `type31`, mapper rule, connectivity reference and derived
  columns.
- `BANC_type32_counts.csv`, `BANC_mapper_rules.csv`,
  `BANC_mapper_changes.csv`, `BANC_connectivity_reference.csv`.
- `LabelMapper_clock_32types_working.csv` — 32-type working map
  (FAFB 242 / MCNS 245 / BANC 198 cells).
- Figure: `figures/cd2_d1_regrouping/BANC_type32_mapper_update.png/svg`.
- Script: `198_banc_type32_mapper.py`.

## Gates — all green

- 198 BANC cells; all 32 types represented.
- 20 changed cells; BANC d3 = 15.
- Majority assignment uses a 2/3 threshold; CB3612 (6/10) kept cd2 and CB3764
  (2/3) kept cd1.
- 32-type working LabelMapper sums to 242 FAFB / 245 MCNS / 198 BANC.
- Connectivity reference computed for 197 matrix cells (one BANC cell,
  `720575941487532610`, is absent from the BANC similarity matrix and has a
  blank reference).

## Caveats

- The bridge is **native-type level**, not a one-to-one bodyId homolog call;
  a BANC native type can contain multiple cells and its MCNS/FAFB links are
  many-to-one.
- BANC d3 = 15 while MCNS/FAFB d3 = 10/11. This is deliberate: the mapper is
  the authority and connectivity/count balancing is reference only.
- This is a **working** type-32 table. The canonical 31-type BANC table, decks
  and heatmaps still use the old labels; propagating type32 is a separate
  production step.
- BANC `CB3612` remains cd2 on a 6/10 majority; a cell-level mapper or
  morphology check could split it later.
- No synapses; connectivity is used only for the reference columns.

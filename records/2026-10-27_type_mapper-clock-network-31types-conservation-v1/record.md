# 133 — 31-type conservation classes  (2026-10-27)

**Question.** Which of the 31 × 31 directed type pairs does each volume carry at the ≥3 floor, and how many volumes carry each pair?

**Method.** The 21-type `11_conservation_classes.csv` is the union of `64`'s all-three standard run, one class per edge. Its presence columns are exactly `63`'s per-volume edge sets, so the same table is built here from the three `01_baseline_network_*` tables — gated by rebuilding the tracked 21-type table from the tracked 21-type `01` tables first, cell for cell (edge set, class, presence, every weight).

**Counts.** Union **444** edges: unique **162**, shared **145**, conserved in 3 **137**; **517** of the 961 pairs carried by nobody.

**Output.** `data/clock-network-31types/tables/11_conservation_classes.csv` — the same twelve columns as the 21-type table.

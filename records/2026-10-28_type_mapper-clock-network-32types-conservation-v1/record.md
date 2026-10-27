# 142 — 32-type conservation classes  (2026-10-28)

**Question.** Which of the 32 × 32 directed type pairs does each volume carry at the ≥3 floor, and how many volumes carry each pair?

**Method.** The 21-type `11_conservation_classes.csv` is the union of `64`'s all-three standard run, one class per edge. Its presence columns are exactly `63`'s per-volume edge sets, so the same table is built here from the three `01_baseline_network_*` tables — gated by rebuilding the tracked 21-type table from the tracked 21-type `01` tables first, cell for cell (edge set, class, presence, every weight).

**Counts.** Union **469** edges: unique **172**, shared **158**, conserved in 3 **139**; **555** of the 961 pairs carried by nobody.

**Output.** `data/clock-network-32types/tables/11_conservation_classes.csv` — the same twelve columns as the 21-type table.

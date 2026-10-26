# 135 — 31-type coverage heatmap pages  (2026-10-27)

**Question.** The `76` coverage family on the 31-type regrouping: for each type-edge, what share of the source label's neurons send it (presynaptic) and of the target label's neurons receive it (postsynaptic), per volume and as the three-volume average; plus connection coverage and mean bodyId-pair strength.

**Method.** `76`'s own matrix assembly and vispath renderer, pointed at 134's 31-type `14`/`15` tables, 133's `11` classes and 131's `01` tables. No backend call.

**Outputs.** `data/clock-network-31types/figures/coverage/`: sixteen vispath pages — presynaptic, postsynaptic, connection coverage and mean bodyId-pair strength, each for FAFB/MCNS/BANC plus the three-volume average — and `coverage_manifest.json`.

**Inputs.** 31-type union: 444 cells; classing matches on all of them (gated). Filled-cell values: BANC/connection 205 cells; BANC/postsynaptic 205 cells; BANC/presynaptic 205 cells; BANC/strength 205 cells; FAFB/connection 319 cells; FAFB/postsynaptic 319 cells; FAFB/presynaptic 319 cells; FAFB/strength 319 cells; MCNS/connection 339 cells; MCNS/postsynaptic 339 cells; MCNS/presynaptic 339 cells; MCNS/strength 339 cells; average/connection 444 cells; average/postsynaptic 444 cells; average/presynaptic 444 cells; average/strength 444 cells.

# 144 — 32-type coverage heatmap pages  (2026-10-28)

**Question.** The `76` coverage family on the 32-type regrouping: for each type-edge, what share of the source label's neurons send it (presynaptic) and of the target label's neurons receive it (postsynaptic), per volume and as the three-volume average; plus connection coverage and mean bodyId-pair strength.

**Method.** `76`'s own matrix assembly and vispath renderer, pointed at 143's 32-type `14`/`15` tables, 142's `11` classes and 140's `01` tables. No backend call.

**Outputs.** `data/clock-network-32types/figures/coverage/`: sixteen vispath pages — presynaptic, postsynaptic, connection coverage and mean bodyId-pair strength, each for FAFB/MCNS/BANC plus the three-volume average — and `coverage_manifest.json`.

**Inputs.** 32-type union: 469 cells; classing matches on all of them (gated). Filled-cell values: BANC/connection 213 cells; BANC/postsynaptic 213 cells; BANC/presynaptic 213 cells; BANC/strength 213 cells; FAFB/connection 333 cells; FAFB/postsynaptic 333 cells; FAFB/presynaptic 333 cells; FAFB/strength 333 cells; MCNS/connection 359 cells; MCNS/postsynaptic 359 cells; MCNS/presynaptic 359 cells; MCNS/strength 359 cells; average/connection 469 cells; average/postsynaptic 469 cells; average/presynaptic 469 cells; average/strength 469 cells.

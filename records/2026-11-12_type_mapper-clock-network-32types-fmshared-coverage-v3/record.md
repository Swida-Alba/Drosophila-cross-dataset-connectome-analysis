# 150 — FMshared coverage and pair strength  (2026-11-12)

**Question.** For the FAFB+MCNS shared type edges, how much of each label's roster is engaged, and how strong is a connected bodyId pair, in FAFB, MCNS and their average?

**Method.** `15_bodyid_pair_edges_<ds>.csv` filtered to the **264** FAFB∧MCNS shared type edges and run through `76`'s coverage/strength reductions. The average is the elementwise FAFB/MCNS mean; its fill class is BANC support (Greens = supported, Oranges = FM only).

**Outputs.** `FMshared_BANCsupported/coverage/`: twelve pages — presynaptic, postsynaptic and connection coverage plus mean bodyId-pair strength, each for FAFB, MCNS and the average — and `coverage_manifest.json`. Coverage is on 0–100 %; strength is on a shared 0–75 synapse domain. All pages carry the FM heatmap settings (sqrt, Show Values, 0 ignored, square cells), dashed group separators, top-down rows, exact cell-edge ranges and 250,250,250 zero/none cells; the per-volume pages use the darkened theme hue. Connection coverage opens linear and the mean-strength average opens Log10.

# 104 — module path networks  (2026-10-25)

**Question.** What do the module→clock and clock→module path
sets look like per volume, shared and conserved?

**Rule.** Top-3 per (source group, target) pair only; shared
and conserved pages carry complete mapped paths. Relays are
canonicalized to male-CNS v1.0; clock and module-group labels
stay fixed. Each direction has five combined views plus
per-family pages.

**Counts.** Simple policy (`chain_revisit=0`). Input conserved **956
paths / 608 edges / 278 nodes**, 21/21 clock types; output conserved
**697 / 306 / 164**, 19 clock sources. Group nodes keep settled module
labels; relays use the male-CNS main label with alternatives; all other
fallback labels drop the dataset/module prefix. NT palette: 5-HT
`#B414B4`, DA `#B41E1E`; edge alpha follows the adjusted-ratio bands.
Pages are under `figures/group/`.

**Coverage.** input/native_FAFB/top3 941 paths; input/native_MCNS/top3 630 paths; input/native_BANC/top3 750 paths; input/shared/top3 563 paths; input/conserved/all 956 paths; input/native_FAFB/top3 63 paths; input/native_MCNS/top3 63 paths; input/native_BANC/top3 63 paths; input/shared/top3 63 paths; input/conserved/all 387 paths; input/native_FAFB/top3 63 paths; input/native_MCNS/top3 63 paths; input/native_BANC/top3 63 paths; input/shared/top3 62 paths; input/conserved/all 16 paths; input/native_MCNS/top3 63 paths; input/native_BANC/top3 63 paths; input/shared/top3 1 paths; input/native_FAFB/top3 63 paths; input/native_MCNS/top3 63 paths; input/native_BANC/top3 63 paths; input/shared/top3 63 paths; input/conserved/all 22 paths; input/native_FAFB/top3 63 paths; input/native_MCNS/top3 63 paths; input/native_BANC/top3 62 paths; input/shared/top3 63 paths; input/conserved/all 100 paths; input/native_FAFB/top3 63 paths; input/native_MCNS/top3 63 paths; input/native_BANC/top3 63 paths; input/shared/top3 63 paths; input/conserved/all 15 paths; input/native_FAFB/top3 374 paths; input/native_BANC/top3 123 paths; input/native_FAFB/top3 63 paths; input/native_MCNS/top3 63 paths; input/native_BANC/top3 63 paths; input/shared/top3 63 paths; input/conserved/all 80 paths; input/native_FAFB/top3 189 paths; input/native_MCNS/top3 189 paths; input/native_BANC/top3 187 paths; input/shared/top3 185 paths; input/conserved/all 336 paths; output/native_FAFB/top3 1320 paths; output/native_MCNS/top3 1001 paths; output/native_BANC/top3 1129 paths; output/shared/top3 1002 paths; output/conserved/all 697 paths; output/native_FAFB/top3 63 paths; output/native_MCNS/top3 60 paths; output/native_BANC/top3 60 paths; output/shared/top3 45 paths; output/native_FAFB/top3 63 paths; output/native_MCNS/top3 60 paths; output/native_BANC/top3 60 paths; output/shared/top3 46 paths; output/native_FAFB/top3 57 paths; output/native_MCNS/top3 54 paths; output/native_BANC/top3 54 paths; output/shared/top3 48 paths; output/native_FAFB/top3 500 paths; output/native_MCNS/top3 360 paths; output/native_BANC/top3 513 paths; output/shared/top3 436 paths; output/conserved/all 379 paths; output/native_FAFB/top3 63 paths; output/native_MCNS/top3 60 paths; output/native_BANC/top3 54 paths; output/shared/top3 55 paths; output/conserved/all 12 paths; output/native_FAFB/top3 186 paths; output/native_MCNS/top3 179 paths; output/native_BANC/top3 172 paths; output/shared/top3 165 paths; output/conserved/all 70 paths; output/native_FAFB/top3 388 paths; output/native_MCNS/top3 228 paths; output/native_BANC/top3 216 paths; output/shared/top3 207 paths; output/conserved/all 236 paths

**Outputs.** `4x_*_{paths,edges,nodes,summary}.csv`,
`4x_coverage.csv`, `4x_group_map.csv` and the pages under
`figures/group/{conserved,input,output}/`.

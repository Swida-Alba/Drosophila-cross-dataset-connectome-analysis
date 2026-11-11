# 160 — FMshared_noBANC: the FMshared set with no BANC support (2026-11-11)

**Question.** Which FAFB∧MCNS shared clock connections survive when BANC's support is removed entirely — the FAFB+MCNS-only class of `149`'s FMshared set, at the same ≥3 floor?

**Basis.** The same lane tables as `149`; every page holds only objects BANC does not carry (type edge / mirror pair / I/O edge). The relay family is strict: an exact shared path survives only when neither hop has a BANC direct type edge at ≥3 and BANC does not relay the pair either; 65 shared pairs → 34 without a BANC relay → **14 pairs / 15 paths** after the hop rule (35 paths die on a BANC-supported hop).

**Counts.** Type edges **109** (of 264 FM-shared); transmitter Glut 78 / ACh 14 / no agreement 17; hemisphere **88 ipsi / 20 contra** (networks 216/108/88/20 edges); relay pair page **14 edges**, resolved **25 hops / 11 classes**, all-paths **27 hops / 12 classes**, all dashed; direct I/O **1,444** edges (heatmaps top 100 of 375 input / 368 output partners; top-10 networks re-rendered, files drop the `_BANC` part); coverage **12 pages on 109 edges**; adj1pct **empty** (all 9 FM-only pairs clearing >1 % use a BANC-supported hop — manifest + README only); adj1pct hemisphere **ipsi 22 / contra 8**.

**Encoding.** Same page family, file names, settings and FAFB+MCNS mean values as `FMshared_BANCsupported/`; every class collapses to one (Oranges = FAFB+MCNS only); heatmap domains re-derived from the subset (the type matrix keeps 0–800); saved 64/32-node layouts reused; heatmaps open on √ / values / 0 ignored / square cells.

**Outputs.** `data/clock-network-32types/FMshared_noBANC/` (16 pages, coverage/, adj1pct/, adj1pct/hemisphere/, README, manifest, 5 tables). The manifest.json in the folder is this record's run manifest.

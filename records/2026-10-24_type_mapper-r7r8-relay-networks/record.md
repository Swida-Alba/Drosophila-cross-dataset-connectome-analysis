# 99 — relay-inclusive native/shared/conserved networks  (2026-10-24)

**Question.** Under `CRITERIA.md`, what do the per-dataset,
FAFB+MCNS shared-path and fully conserved networks look like
with clock relays allowed and intra-clock edges hideable?

**Inputs.** `clock_net_r7r8_relay_lt1_v1/production/`:
DROCAT 495a6ac5, type-simple, `--type-top-k 1000`,
`--allow-clock-relays`, common max-of-local Lt, bound Lt+1.

**Result.** Conserved **51**, shared FAFB+MCNS **6,704**. Ten pages: per-dataset (3 volumes), shared with BANC edge support, conserved; each top-3 and all-accepted. The top-3 page keeps top-3 per final clock target (mean realized adjusted ratio, then weight, then support) plus all conserved paths; the conserved top-3 ranks within the conserved set. Intra-clock edges are the standalone `Intra-clock relay` group; hiding it is the first-clock view.

**Shared all-accepted coverage.** FAFB 6,704/20,717 paths (32.4%), MCNS 6,704/17,887 (37.5%), BANC 51/1,049 (4.9%); BANC supports 191/1,585 shared-topology edges (12.1%) at edge level, but only 51/6,704 shared paths are complete in BANC (0.8%); edge support is not path support.

**Conserved network.** 51 paths, 70 edges, 44 nodes, 20/21 clock types, 15 clock→clock edges; shared top-3 112 paths / 154 edges.

**Missing conserved target(s).** DN1pC has no all-three path (FAFB 1,594, MCNS 1,355, BANC 61; FAFB+MCNS shared 500). The per-dataset and shared networks do reach it.

**Mapping disclosure.** Paths whose mapped form re-enters the
grouped R7/R8 source after position 0 are excluded, and equal
mapped paths collapse to the strongest realization:
FAFB 22,468 -> 20,717 (1,751 dropped/collapsed)
MCNS 19,412 -> 17,887 (1,525 dropped/collapsed)
BANC 1,092 -> 1,049 (43 dropped/collapsed)
Coverage denominators use the kept native path sets.

**Outputs.** `29_{view}_{version}_{paths,edges,nodes,summary}.csv`,
`29_network_coverage.csv`, `29_mapping_drops.csv`, and
`clock_r7r8_to_clock_{view}_{version}_network.html`.

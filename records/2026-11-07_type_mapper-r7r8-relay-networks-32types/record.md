# 99 — relay-inclusive native/shared/conserved networks  (2026-11-07)

**Question.** Under `CRITERIA.md`, what do the per-dataset,
FAFB+MCNS shared-path and fully conserved networks look like
with clock relays allowed and intra-clock edges hideable?

**Inputs.** `clock_net_r7r8_relay_lt1_v1/production/`:
DROCAT 84b5d0b2 clean, type-simple, `--type-top-k 1000`,
`--allow-clock-relays`, common max-of-local Lt, bound Lt+1.

**Result.** Conserved **68**, shared FAFB+MCNS **9,335**. Ten pages: per-dataset (3 volumes), shared with BANC path support, conserved; each top-3 and all-accepted. The top-3 page keeps top-3 per (source type, target type) pair (mean realized adjusted ratio, then weight, then support); no all-conserved padding. Shared BANC support is path-level on the complete shared path; the conserved top-3 ranks within the conserved set. Intra-clock edges are the standalone `Intra-clock relay` group; hiding it is the first-clock view.

**Shared all-accepted coverage.** FAFB 9,335/28,150 paths (33.2%), MCNS 9,335/24,466 (38.2%), BANC 68/1,633 (4.2%); BANC supports 68/9,335 shared paths (0.7%) at path level; 85/1,826 shared-topology edges lie on at least one supported path (4.7%), while 242/1,826 edges are present somewhere in BANC (13.3%, edge-level diagnostic only).

**Conserved network.** 68 paths, 85 edges, 51 nodes, 26/32 clock types, 19 clock→clock edges; shared top-3 192 paths / 172 edges.

**Missing conserved target(s).** APDN3c has no all-three path (FAFB 427, MCNS 396, BANC 23; FAFB+MCNS shared 195); DN1pC has no all-three path (FAFB 1,694, MCNS 1,469, BANC 92; FAFB+MCNS shared 526); s-CPDN3a1 has no all-three path (FAFB 1,066, MCNS 1,042, BANC 127; FAFB+MCNS shared 372); s-CPDN3c1 has no all-three path (FAFB 81, MCNS 92, BANC 27; FAFB+MCNS shared 51); s-CPDN3cd1 has no all-three path (FAFB 80, MCNS 68, BANC 22; FAFB+MCNS shared 38); s-CPDN3d3 has no all-three path (FAFB 1,063, MCNS 1,018, BANC 52; FAFB+MCNS shared 429). The per-dataset and shared networks do reach it.

**Mapping disclosure.** Paths whose mapped form re-enters the
grouped R7/R8 source after position 0 are excluded, and equal
mapped paths collapse to the strongest realization:
FAFB 30,245 -> 28,150 (2,095 dropped/collapsed)
MCNS 26,334 -> 24,466 (1,868 dropped/collapsed)
BANC 1,728 -> 1,633 (95 dropped/collapsed)
Coverage denominators use the kept native path sets.

**Outputs.** `29_{view}_{version}_{paths,edges,nodes,summary}.csv`,
`29_network_coverage.csv`, `29_mapping_drops.csv`, and
`clock_r7r8_to_clock_{view}_{version}_network.html`.

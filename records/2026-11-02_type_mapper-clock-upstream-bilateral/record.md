# 193 — non-clock bilateral clock upstream neurons  (2026-11-02)

**Question.** For each of the 32 clock types, which individual
non-clock presynaptic neurons synapse (>=3) onto both a left and a
right clock neuron of the same type, in FAFB, MCNS and BANC?

**Method.** Direct bodyId cache scan at >=3 synapses, autapses
removed; clock roster 242/245/197; sides from FAFB `hemisphere`,
MCNS `somaSide` and the curated BANC 197 side table. A strict
bilateral neuron has >=1 L and >=1 R target of the same clock type;
population-only types are kept separately. The upstream type ->
clock-type edge must clear `connection_ratio_adj > 1 %` in `183`'s
L1 table; strict bodies of types that fail the gate are dropped.
Only non-clock presynaptic neurons are kept; clock-to-clock pairs
are excluded. Upstream types are AUTO-mapped for the F/M shared
table.

**Counts.** FAFB 263 unique strict non-clock bodies / 465 body–clock-type rows after a 1 % type gate (568 before, 103 dropped) over 31/32 types; MCNS 329 unique strict non-clock bodies / 633 body–clock-type rows after a 1 % type gate (868 before, 235 dropped) over 32/32 types; BANC 132 unique strict non-clock bodies / 188 body–clock-type rows after a 1 % type gate (211 before, 23 dropped) over 29/32 types.

**FAFB+MCNS shared.** 332 collective bilateral upstream
types; 132 are
strict in both volumes.

**Top non-clock bilateral neuron.** FAFB SLP270 L (51 clock neurons over 8 types); MCNS SLP270 R (64 clock neurons over 10 types); BANC SMP518 L (29 clock neurons over 5 types).

**L/R merge.** FAFB 37 types merged (cos >= 0.70, Jaccard >= 0.50); MCNS 51 types merged (cos >= 0.70, Jaccard >= 0.50); BANC 19 types merged (cos >= 0.70, Jaccard >= 0.50).

**Top merged group.** FAFB SLP270 (1+1 cells; 51+47 -> 61 union clock neurons); MCNS SLP270 (1+1 cells; 59+64 -> 76 union clock neurons); BANC CB0710 (2+2 cells; 16+17 -> 20 union clock neurons).

**FAFB+MCNS aligned (BANC excluded).** 69 shared / 28 FAFB-only / 43 MCNS-only; summed targets 901 + 1,362 = 2,263; shared types cover 221/242 + 238/245 clock neurons, all aligned 223/242 + 239/245. Merged-in-both subset: 21 types, 510 instances, coverage 153/242 + 177/245.

**Top aligned types.** SLP270 61+76=137; SMP509(SMP509a/SMP509b) 49+56=105; AN05B101(AN_multi_92/AN_multi_97) 24+72=96; AVLP594 42+49=91; DNpe053 29+62=91.

**Hub-clock upstream.** 5th-LNv 3 FAFB / 7 MCNS; LNd_CRY+_ITP+ 13 FAFB / 11 MCNS; DN1pA 20 FAFB / 27 MCNS. aMe12 dominates 5th-LNv and LNd_CRY+_ITP+; DN1pA's
upstream set is disjoint from theirs.

**Hub upstream merged by type.** FAFB 12 types (5th-LNv+LNd_CRY+_ITP+ 3, DN1pA 9); top SMP285 8 targets/146 syn, DNpe035 8 targets/60 syn, SMP523 7 targets/89 syn; MCNS 13 types (5th-LNv+LNd_CRY+_ITP+ 2, DN1pA 11); top SMP523 8 targets/307 syn, SMP285 8 targets/260 syn, SMP582 8 targets/146 syn.

**Caveat.** Structural >=3-synapse count, not a functional test;
the 1 % adjusted-ratio gate is applied to the upstream type -> clock
type edge, not to the individual body. Clock-to-clock pairs are
excluded. BANC s-CPDN3d3 is right-side only.

**Provenance.** DROCAT `d46f785733c510b0b2a075549cf9bcff6b1291d1`,
dirty=False; script
`analysis/193_clock_upstream_bilateral.py`.

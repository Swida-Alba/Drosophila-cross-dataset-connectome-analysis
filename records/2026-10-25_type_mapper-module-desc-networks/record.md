# 107 — descending type-level networks  (2026-10-25)

**Question.** Draw the clock → descending cell-type paths.

**Rule.** Type-level top-3 per (clock source, descending type)
pair per volume; conserved = exact mapped path in all three.
The multi-GB descending tables are streamed; no shared page.

**Counts.** Mapped path sets FAFB **3,755,219** / MCNS **4,453,573** /
BANC **3,866,084**; conserved **11,309 paths / 3,309 edges / 1,358
nodes**, 10 clock sources and 317 descending types. Per family DNge
3,000, DNg 2,380, DN_other 1,797, DNpe 1,786, DNp 1,638, DNd 430,
DNc 278. All paths have `chain_revisit=0`. The 50 M descending cap was
hit, so top-k is not fully certified.

**Outputs.** `5x_output_desc_*` tables and the type-level
descending pages under `figures/type/`.

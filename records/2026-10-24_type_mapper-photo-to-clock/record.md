# 101 — photo-to-clock merged lane  (2026-10-24)

**Question.** Do R7/R8 and R1-6/HBeyelet together reproduce the
union of the separate runs, and what is the merged network?

**Verification.** The combined production's raw path set equals
the union of the R7/R8 and visual productions exactly: FAFB
**28,431**, MCNS **23,793**, BANC **6,583**; 0 paths only in
the combined run and 0 only in the union.

**Merged network.** FAFB 26,660 / MCNS 22,265 / BANC 6,524 canonical paths; shared **8,239**; conserved **168**; missing conserved targets {}.
Top-3 is per (source group, target) pair only; the all-accepted
pages hold the complete material. R7/R8 paths use full-path
BANC support; R1-6/HBeyelet paths use downstream-suffix support
and their first-layer edges are always dashed.

**Outputs.** `31_{view}_{version}_{paths,edges,nodes,summary}.csv`
for the five views × two versions, `31_network_coverage.csv`,
`31_path_equality.csv`, `31_photo_source_map.csv`, and
`photo_to_clock_{view}_{version}_network.html`.

**Display naming (follow-up, 2026-10-24).** Shared/conserved pages now
label an auto-resolved relay `MCNS(FAFB/BANC alternatives)`: male-CNS main
name, only differing FAFB/BANC spellings in `/`-joined parentheses, and no
alias that is itself another node of the same graph. Clock targets, the
four photo source groups and BANC's visual bootstrap groups stay verbatim.
Hover lists `Names by dataset`; node tables gained `label` and
`dataset_info`. Labelled nodes: conserved all 12/65 (top-3 11/59), shared
all 190/454 (top-3 47/127). Topology, path sets and all verified counts are
unchanged.

**Label line break (109).** Shared/conserved node labels now put the
`(FAFB/BANC)` alternatives on a second line; `109` rewrote only labels and
preserved ids/positions/layout keys. See
`records/2026-10-24_type_mapper-wrap-parenthetical-node-labels/`.

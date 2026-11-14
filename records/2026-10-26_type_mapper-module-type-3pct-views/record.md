# 102/103/105/119 — directional 3 % module production, EB/FB census and type-level views  (2026-10-26)

**Question.** Run the directional module lanes at the exact 3 % gate, with EB/FB
as new input modules and the sleep module removed; render each module at the
native type level with 3 % top-3 per pair and 5 % all accepted paths, and
support shared edges with BANC direct edge finding.

**Scope.** 25 group labels: input = original input modules minus sleep + EB/FB;
output = original output modules minus sleep. EB/FB are input-only; the sleep
module is removed (ER5/ER2 -> EB, AstA1 -> other_peptidergic). `102` records
the EB/FB selectors, precedence 0, the moved-bodyId overlap and the dropped
unique labels. Input labels present: FAFB 17 / MCNS 16 / BANC 18; output:
FAFB 20 / MCNS 18 / BANC 20.

**Group productions (3 %).** Input FAFB **66,862** / MCNS **72,802** / BANC
**6,093** paths; output FAFB **11,621** / MCNS **7,081** / BANC **980**.
Input discovery 8 hops, output 6 hops; input validation_cap/no_path
0/2/2 and 189/148/190; output 106/91/106 and 247/240/247.

**Type-level productions (3 %).** Input FAFB **272,831** / MCNS **321,809** /
BANC **10,658** paths; output nondesc FAFB **23,553** / MCNS **14,149** /
BANC **2,703**, output desc FAFB **1,648** / MCNS **744** / BANC **192**.
802 type labels. All type pairs inherited the group 3 % scope and are
`validation_cap`; the type-level gate is green.

**Shared type-level set.** Input **1,964** exact FAFB+MCNS paths across 8
modules; output **only 58** paths, all `secretory_CAPA::CAPA` — the exact
type-level shared match is much sparser than the group-level output and the
inherited output scope leaves most type pairs with no path. This is reported,
not padded: modules without a shared type-level path have no shared page;
their per-dataset paths remain in `source_data/`.

**Pages.** 9 shared pages (**8 input + 1 output**) and 5 five-percent pages. 3 % pages are top-3 per `(source type, target)` pair; 5 % pages are all
accepted shared paths >5 %, not top-3 subsets. Input EB/FB type nodes are the
normalized ER family / FB type labels; AstA1 is `other_peptidergic::AstA1`.
Visceral is MCNS-only at 2 % (454 paths, 52 top-3, no 5 %).

| direction | module | threshold | shared paths | top-3 paths | all >5 % | supported top-3 | page |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| input | EB | 3 % | 70 | 68 | 4 | 57 | `figures/input/EB-to-clock_3pct_shared.html` |
| input | FB | 3 % | 123 | 102 | 6 | 74 | `figures/input/FB-to-clock_3pct_shared.html` |
| input | dopamine | 3 % | 268 | 167 | 0 | 97 | `figures/input/dopamine-to-clock_3pct_shared.html` |
| input | octopamine_tyramine | 3 % | 509 | 138 | 31 | 104 | `figures/input/octopamine_tyramine-to-clock_3pct_shared.html` |
| input | other_peptidergic | 3 % | 411 | 138 | 26 | 94 | `figures/input/other_peptidergic-to-clock_3pct_shared.html` |
| input | serotonin | 3 % | 15 | 15 | 0 | 17 | `figures/input/serotonin-to-clock_3pct_shared.html` |
| input | thermo_hygro | 3 % | 568 | 269 | 51 | 130 | `figures/input/thermo_hygro-to-clock_3pct_shared.html` |
| input | visceral | 2 % | 454 | 52 | 0 | 29 | `figures/input/visceral-to-clock_2pct_shared.html` |
| output | secretory_CAPA | 3 % | 58 | 26 | 0 | 35 | `figures/output/clock-to-secretory_CAPA_3pct_shared.html` |

**BANC direct support.** Input fetch: **54,141 bodyId connections -> 512**
canonical/visual type edges; output: **1,107 -> 47**. Every page edge carries
FAFB/MCNS weight/ratio/adj and BANC direct fields; solid = supported, dashed
= absent. No path-level support is drawn.

**Cutoffs.** 142 pair rows hit top-1000 or a budget; the type-level pair
table is `tables/pair_budget.csv`. The shared pages of the 9 modules with a
page are not cutoff-limited above 5 %; the 5 % pages are complete for those
modules. Many output type pairs have no shared path at all (see above).

**Data.** `source_data/<direction>/<ds>_{paths,edges,nodes}.csv` are the
type-level per-dataset stores; `tables/<direction>/<module>/` holds full,
3pct_top3 and 5pct_all views; `tables/module_network_summary.csv` and
`tables/pair_budget.csv` are the summaries. The 2026-10-25 group-level
generation is archived at `archive/2026-10-26_superseded-module-group-level/`.

**Provenance.** DROCAT `495a6ac5`, clean. Scripts: `102` (census), `103`
(group scope), `105` (type paths), `119` (views/direct support).

**Caveat.** Because the type-level shared match is exact and the output
scope is inherited, only secretory_CAPA has a shared output page; the other
output modules have per-dataset paths but no shared page. The 3 % top-3
selection is complete for the modules shown; the 5 % page is all accepted
paths above 5 % and is not a superset/subset of the 3 % top-3 page.

**Diagnostics (`120`).** 157 split single-volume top-3 diagnostic pages cover the
modules with per-dataset type-level paths but no shared page: input
`sensory_ascending` (3 volumes), output `descending_DNc` and the secretory
groups (23 volume pages). See
`records/2026-10-26_type_mapper-module-type-diagnostics/` and
`data/clock-paths/modules/3pct/tables/diagnostic_summary.csv`. Modules with no
3 % type-level paths at all have no page.

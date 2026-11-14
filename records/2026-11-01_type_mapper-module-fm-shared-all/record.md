# All-module FM shared networks — exact native types (2026-11-01)

**Question.** Give every current module-direction pair an FAFB+MCNS shared
network at 1 %, 3 % and 5 %, with BANC direct support, exact native-type
nodes, and an explicit empty state where no shared path exists.

**Confirmed design (2026-10-31).** Exact `<module>::<canonical type>` nodes;
current 38 directional pairs (18 input / 20 output); one page per
module-direction-threshold (114 pages); empty-state pages; unified 1 %
threshold target.

**Measured execution.** The full all-module 1 % type-level union run (5,312
input FAFB type pairs) was stopped after >10 minutes without finishing its
first volume. Execution therefore uses:

- stored type-level 1 % sparse roots for sensory, the nine secretory input
  groups, amines/other/descending/secretory-minus-CAPA output;
- new 1 % dense-input roots for EB, FB, dopamine, OA/TA, other,
  serotonin, thermo/hygro and visceral (1 % group scope), plus `secretory_CAPA`
  output;
- the stored type-level 3 % root for all modules;
- the union of 1 % and 3 % exact shared paths for the 5 % view.

This is a **per-production threshold set**, not a nested-root claim. The
gate table `tables/gate_threshold_overlap.csv` reports the measured overlap.

**Results.** **114 pages / 38 shared / 76 empty.**

| direction | 1 % shared | 3 % shared | 5 % shared |
| --- | ---: | ---: | ---: |
| input | 8 | 7 | 5 |
| output | 14 | 1 | 3 |

1 % input shared: EB, FB, dopamine, octopamine/tyramine, other peptidergic,
sensory ascending, serotonin, thermo/hygro. 1 % output shared: all seven
descending families, dopamine, octopamine/tyramine, other peptidergic,
serotonin, `secretory_CAPA`, `secretory_DILP`, `secretory_Hugin`. 3 % output
shared only `secretory_CAPA`. 5 % input: EB, FB, octopamine/tyramine, other
peptidergic, thermo/hygro; 5 % output: `descending_DNpe`, dopamine, other
peptidergic.

**Empty states.** 76 pages are explicit empty states, with the measured
reason. Main hard gaps: input secretory has zero MCNS paths (and FAFB is
absent for CAPA/Hugin/ITP/NSC_unknown); input sensory/serotonin/thermo have
zero FAFB paths at 1 %; visceral is MCNS-only by design; output DNg/DNge/DNpe
have zero MCNS paths at 1 %; CRZ/DH31 are absent from MCNS; ITP has no F/M
path. Empty pages still carry FAFB/MCNS/BANC path counts and BANC support
status.

**Threshold overlap gate.** 3 % shared paths **3,843**; **602** present in
the 1 % shared set, **3,241** missing, across EB, FB, dopamine, OA/TA, other
peptidergic, serotonin, thermo/hygro and CAPA output. The pages use each
threshold's own production (5 %: 1 %∪3 % filtered), so no false nesting is
claimed.

**BANC support.** One direct edge fetch per direction over the union
topology, ≥3 synapses. `tables/direct_input.csv` and
`tables/direct_output.csv` carry the per-edge support; pages use
solid/dashed support lines.

**Deliverable.** `data/clock-paths-32types/modules/fm_shared_all/`:
114 pages, `tables/{1pct,3pct,5pct}/<direction>/<module>/`, summaries,
gate and pair-budget tables, README.

**Provenance.** Dense/CAPA 1 % productions and all rendering/direct fetches
ran on DROCAT `5727693e` with `drocat_dirty: true` (uncommitted vispath
label-fit files); stored 1 % sparse and 3 % roots retain their earlier
provenance. See `provenance.json` and `run_manifest.json`.

**Rerun.** `python analysis/163_module_fm_shared_all.py --stage scope`;
`python analysis/163_module_fm_shared_all.py --stage produce --confirm`
(only the dense/CAPA roots if absent); `python
analysis/164_module_fm_shared_views.py`.

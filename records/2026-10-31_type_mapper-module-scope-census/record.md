# 102 — module scope census  (2026-10-31)

**Question.** Which bodyIds implement each requested module,
which labels are conserved/shared/unique, and which bodyId
has exactly one primary module?

**Scope.** The exclusive precedence is EB/FB > secretory NSCs
> amines > descending DN families > thermo/hygro > visceral >
sensory ascending > other peptidergic. The sleep module is
removed (ER5/ER2 -> EB, AstA1 -> other peptidergic).
Conservation is on the module label described in the script
docstring; secretory conserves by substance, OA/TA by
PFR/PFG/OA family, descending by DN family.

**Findings.** Visceral has only one cross-volume label
(`SNxx17`, MCNS+BANC); the FAFB/MCNS pharyngeal native labels
are all single-volume and are in the dropped table. BANC
serotonin uses exact `Verified NT type=serotonin` plus DPM;
co-transmitter rows are excluded. dFB/FB2* and EB R3/R4 are
now EB/FB native types; no sleep group remains.

**Kept bodyIds.** EB/EB 756; FB/FB 1243; descending/descending 3911; dopamine/dopamine 954; octopamine_tyramine/octopamine_tyramine 293; other_peptidergic/other_peptidergic 46; secretory/secretory 228; sensory_ascending/sensory_ascending 953; serotonin/serotonin 179; thermo_hygro/thermo_hygro 296; visceral/visceral 26

**Dropped unique.** EB/EB 72; FB/FB 455; dopamine/dopamine 32; octopamine_tyramine/octopamine_tyramine 12; other_peptidergic/other_peptidergic 20; sensory_ascending/sensory_ascending 2448; serotonin/serotonin 10; thermo_hygro/thermo_hygro 16; visceral/visceral 271

**Not runnable.** none

**Outputs.** `module_seed_census.csv`, `module_scope_*.csv`,
`dropped_unique_*.csv`, `module_label_support.csv`,
`module_overlap.csv`, `module_summary.csv`,
`excluded_unresolved.csv`, `module_mapping_conflicts.csv`.

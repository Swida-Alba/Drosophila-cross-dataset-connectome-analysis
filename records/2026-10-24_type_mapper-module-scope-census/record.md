# 102 — module scope census  (2026-10-24)

**Question.** Which bodyIds implement each requested module,
which labels are conserved/shared/unique, and which bodyId
has exactly one primary module?

**Scope.** The exclusive precedence is secretory NSCs > amines
> explicit sleep (ER5, ER2, AstA1) > descending DN families >
thermo/hygro > visceral > sensory ascending > other
peptidergic. Conservation is on the module label described in
the script docstring; secretory conserves by substance, OA/TA
by PFR/PFG/OA family, descending by DN family.

**Findings.** Visceral has only one cross-volume label
(`SNxx17`, MCNS+BANC); the FAFB/MCNS pharyngeal native labels
are all single-volume and are in the dropped table. BANC
serotonin uses exact `Verified NT type=serotonin` plus DPM;
co-transmitter rows are excluded. dFB and EB R3/R4 are
excluded from sleep for lack of a native crosswalk.

**Kept bodyIds.** descending/descending 3911; dopamine/dopamine 954; octopamine_tyramine/octopamine_tyramine 293; other_peptidergic/other_peptidergic 40; secretory/secretory 228; sensory_ascending/sensory_ascending 953; serotonin/serotonin 191; sleep/sleep_AstA1 6; sleep/sleep_ER2 127; sleep/sleep_ER5 63; thermo_hygro/thermo_hygro 296; visceral/visceral 26

**Dropped unique.** dopamine/dopamine 32; octopamine_tyramine/octopamine_tyramine 12; other_peptidergic/other_peptidergic 20; sensory_ascending/sensory_ascending 2448; serotonin/serotonin 10; thermo_hygro/thermo_hygro 16; visceral/visceral 271

**Not runnable.** none

**Outputs.** `module_seed_census.csv`, `module_scope_*.csv`,
`dropped_unique_*.csv`, `module_label_support.csv`,
`module_overlap.csv`, `module_summary.csv`,
`excluded_unresolved.csv`, `module_mapping_conflicts.csv`.

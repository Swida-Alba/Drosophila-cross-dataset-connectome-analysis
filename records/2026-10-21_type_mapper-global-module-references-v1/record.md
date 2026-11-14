# 83 — global module neuron references  (2026-10-21)

**Question.** Which native types and bodyIds in FAFB, male-CNS and BANC implement the sensory, secretory, modulatory, sleep, feeding and motor populations named in the global clock input/output plan?

**Method.** Read-only selection over the three neuron indexes by their own fields (`super_class`/`superclass`, `cell_class`/`class`/`subclass`, `Function`, `Class`, `Body Part`, `body_part_effector`, `Verified Neuropeptide`, transmitter annotations and type labels). Clock anchors come from the validated 242/245/198 tables.

**Deliverables.** `_plan/global_module_neuron_references.md` and `data/clock-network/tables/19_global_module_neuron_references.csv`.

**Corrections recorded.** SNpp is not serotonin; R2/R5 map to the ER2/ER5 ring families (candidate); dFB maps to FB2* (candidate, absent in FAFB); TPMN is sensory; FAFB has no VNC; nociceptors are BANC-only; the NSC counts are 80/72/97 and need reconciliation.

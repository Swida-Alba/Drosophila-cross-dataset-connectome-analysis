# 233 — two-layer neurons in sensory→clock paths  (2026-11-07)

**Question.** Which neurons occupy the two layers nearest the clock in the clock-paths-32types sensory module paths, and are they sensory or central relays?

**Method.** Last relay = L1 (direct→clock), second-last = L2, over thermo_hygro + sensory_ascending shared paths; classified by sensory census / 32-type clock / 187 category.

**Result.** thermo_hygro L1: central 3489, clock 2363, visual 115; top: SLP270 579, LHPV6h1 475, DN1pB 412, DN1a 369, 5th-LNv 327 | thermo_hygro L2: central 4675, clock 1165, sensory 70, visual 32, sensory_other 5; top: DN1a 607, VP5+Z_adPN 313, SLP270 307, VP2+_adPN 259, LHAV3p1 220 | sensory_ascending L1: central 38, clock 23; top: DN1pA 8, SLP270 7, DN1a 6, VP2+_adPN 4, SMP529 4 | sensory_ascending L2: central 59, clock 2; top: VP5+Z_adPN 19, LHPV6m1 8, SLP270 7, DNpe035 3, LHAD4a1 3.

**Outputs.** `tables/relay_layers_by_type.csv`, `tables/relay_layer_summary.csv`.

**Caveats.** The two-layer window is dominated by central (and clock→clock) relays; the true sensory sources sit 2–4 hops upstream, so the clock-upstream `sensory_other` E→E label captures only sensory neurons that happen to lie at L2. Path counts, not a new gate.

**Provenance.** DROCAT `0437e855dda5d341720bd3e20de7a84178f09042`, dirty=False; script `analysis/233_sensory_relay_layers.py`.

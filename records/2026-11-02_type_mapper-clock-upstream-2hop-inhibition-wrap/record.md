# 187 — inhibitory two-layer shell hypothesis  (2026-11-02)

**Question.** Is the clock wrapped by an inhibition→inhibition,
excitation→inhibition or inhibition→excitation two-layer motif that
keeps most input from driving it?

**Method.** `183`'s realized L1/L2 routes, classified by transmitter
sign (E = ACh only; I = Glut/GABA; O = modulatory/other incl. histamine; U = unknown);
2×2 E/I motif matrices by weight, neurons and routes; per-clock
stabilizing share and gating coverage; 1 %-gated feedback cycles.
ACh is the only excitatory transmitter; Glut=E is a counterfactual
sensitivity; NT-agreement ≥0.8 is a robustness check.

**Verdict.** With **ACh as the only excitatory transmitter** (GABA and
Glut inhibitory; modulatory/other purple), the **feedforward inhibitory shell**
is supported: L1 input is 
**46.9 / 42.8 / 20.9 % ACh**, **43.6 / 50.4 / 47.0 % inhibitory** of all weight (FAFB/MCNS/BANC); L2 ACh→ACh is **35.4 / 29.0 / 53.2 %** of E/I weight, while the three inhibitory motifs cover **64.6 / 71.0 / 46.8 %**; the **direct I→E+I→I** shell is **36.3 / 41.4 / 21.0 %** and >50 % in **12 / 20 / 13** clock types; median gating coverage is **47.6 / 50.3 / 42.6 %**; and **31 / 31 / 30** clock types cross 50 %. The **most input** claim is partial: gating covers ~48-52 % of the ACh L1→clock weight; the strict three-test feedforward criterion passes in MCNS only (FAFB is a narrow miss). The **closed circle is a minority**: only **5.4 / 4.8 / 5.3 %** of L2 routes have 1 % clock→W feedback, but the loops that do exist preferentially involve the inhibitory motifs: I→I is highest (6.9 / 6.9 / 5.9 %), above E→E (5.0 / 3.7 / 1.5 %), with I→E at 5.6 / 4.7 / 4.0 %. The circle is not clock-wide, but its sign is consistent with the hypothesis. The **Glut=E counterfactual** would reduce the stabilizing share to **22.1 / 26.9 / 29.6 %** and restore the excitatory-dominated reading. The exceptions to the 31/32 are listed in `04_by_clock_type_<ds>.csv`.

**FAFB+MCNS average and E→E input.** Top mean direct-shell types: **s-CPDN3c2, s-CPDN3c1, s-CPDN3d1, LPN, s-CPDN3b1**. E→E input by class (FAFB/MCNS/mean): visual **50.1 / 42.6 / 46.4 %**; central **42.5 / 54.3 / 48.4 %**; clock **2.0 / 2.8 / 2.4 %**. Top types: **Mi15, R8, MeTu3c, MeVP14(MTe05), HRN_VP1l, Mi10, Tm3, SMP482, aMe4, DNp104**. All-input direct shell / Other: FAFB **32.0 / 11.9 %**, MCNS **36.6 / 11.6 %**. The per-type composition figure uses blue for I→E/I→I, green for E→I, two oranges for E→E visual/other, and purple for Other. Full per-type 
tables in `PER_CLOCK_TYPE.md` / `EE_INPUT.md`.

**Validation.** The type-edge aggregate reproduces `01` (337/356/225 intra) and `20` (1,922/2,690/1,159 input; 2,031/2,365/1,260 output) cell for cell, so the feedback counts are tied to the clean published tables.

**Caveats.** Anatomy, not physiology; type-level NT majorities;
synaptic weight ≠ functional strength; BANC predicted NT is
unreliable and excluded from the verdict.

**Provenance.** DROCAT `d46f785733c510b0b2a075549cf9bcff6b1291d1`, dirty=False; script `analysis/187_clock_upstream_inhibition_wrap.py`.

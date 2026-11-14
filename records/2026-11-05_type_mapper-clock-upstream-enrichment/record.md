# 228 — per-clock-type top-5 bilateral upstream enrichment (2026-11-05)

**Question.** Which bilateral upstream types carry each clock
type's input, which are over-represented on it, and which
individual bilateral bodies sit at the top of each list?

**Result.** 132 FM-shared edges over 31 clock types; the top-5 table is 114 rows, and 11/31 clock types have 5 or more FM-shared upstream types, so the list is usually complete rather than a cut.

**Preferred targets (enrichment >= 3, p_T >= 0.5, >= 100 FM-mean synapses).** DN1a <- WED092 106.3x (104 syn, 100 % of its clock mass); DN1pE <- SMP501 79.7x (124 syn, 100 % of its clock mass); APDN3b <- WED184 61.5x (166 syn, 100 % of its clock mass); APDN3d <- CL070_a 43.5x (152 syn, 100 % of its clock mass); APDN3c <- SLP465 34.5x (279 syn, 100 % of its clock mass); LNd_CRY+_ITP+ <- MeVPLo2 25.6x (109 syn, 51 % of its clock mass); LNd_CRY- <- LHPV5i1 22.3x (214 syn, 100 % of its clock mass); LPN <- SMP085 22.1x (161 syn, 100 % of its clock mass); LPN <- oviIN 22.1x (142 syn, 100 % of its clock mass); DN1pA <- SMP285 21.9x (203 syn, 100 % of its clock mass); APDN3a <- MeVPaMe1 20.5x (484 syn, 75 % of its clock mass); l-CPDN3 <- MeVP39 19.8x (103 syn, 100 % of its clock mass); l-CPDN3 <- MeVP15 19.8x (368 syn, 100 % of its clock mass); l-CPDN3 <- aMe8 19.8x (374 syn, 100 % of its clock mass); s-CPDN3c1 <- VP1l+_lvPN 17.8x (186 syn, 100 % of its clock mass); s-CPDN3c2 <- SMP545 17.1x (102 syn, 100 % of its clock mass); LNd_CRY- <- SMP335 16.8x (202 syn, 76 % of its clock mass); DN1pD <- SMP373 14.8x (385 syn, 100 % of its clock mass); LPN <- DNpe048 14.0x (140 syn, 63 % of its clock mass); s-CPDN3c1 <- SMP540 13.1x (166 syn, 73 % of its clock mass); s-CPDN3c2 <- SMP338 11.9x (234 syn, 70 % of its clock mass); l-LNv <- MeVPMe12 10.3x (550 syn, 100 % of its clock mass); l-LNv <- aMe17e 10.3x (117 syn, 100 % of its clock mass); l-LNv <- aMe4 10.3x (1,056 syn, 100 % of its clock mass); LNd_CRY+ <- AVLP075 9.1x (122 syn, 100 % of its clock mass); LNd_CRY+ <- SMP512 9.1x (172 syn, 100 % of its clock mass); LNd_CRY+ <- SMP513 9.1x (198 syn, 100 % of its clock mass); LNd_CRY+ <- SMP516 9.1x (214 syn, 100 % of its clock mass); LNd_CRY+ <- SMP514 9.1x (250 syn, 100 % of its clock mass); LNd_CRY+ <- SMP161 9.1x (308 syn, 100 % of its clock mass).

**Deduplicated list.** 57 unique upstream types head at least one clock type's top-5; together they carry 17,092 of 17,744 FM-mean synapses (96.3 %) and their symmetry factors run 0.03 to 5.85 (pooled 0.625 = 21,438 contra / 34,297 ipsi).

**Symmetry of that list.** 36 types are ipsi-heavier, 21 contra-heavier. Most ipsilateral: aMe8 0.03, SMP335 0.09, aMe4 0.11; most contralateral: SLP368 5.85, OCG02c 2.91, MeVPMe12 2.22. Table `20`'s 14 top-10+hub types pool to 0.936, so the per-clock-type list is the more ipsilateral of the two populations; those hub rows are gated to reproduce `20` cell for cell.

**Method.** Mass is the FAFB+male-CNS mean synapse count of the
FM-shared edge; enrichment is p_T(C)/b(C), both distributions
summing to 1 (gated). Cells are `01`'s gated strict bilateral
bodies on the FM-shared clock types, ranked by bilateral synapses,
with the ipsi/contra split on the same row. Symmetry is `208`'s
rule (ipsi = the cell's own soma side, contra = the other, raw
weights, autapses removed, FAFB + male-CNS pooled) applied to
every type in the deduplicated list.

**Per-edge symmetry (`36`).** The same mass split by the clock type
it lands on: 132 rows, one per FM-shared edge, with the
symmetry factor as the **average of the FAFB and male-CNS factors
(`20`'s `mean_dataset_factor`)** and ipsi/contra as the FAFB+MCNS
**mean of the two volumes' raw counts**. `37` adds the per-volume
counts, both factor definitions and 1094 clock-type rows
including targets outside the FM-shared set. Every edge carries bilateral-cell mass, so no factor is empty. The averaged factor differs from the pooled one by more than 10 % on 23 edges — averaging two
ratios lets a small-ipsi volume count as much as a large one.
`36` is a subset, not a partition: the shared edges hold 17,948 of the 28,994 FM-mean clock synapses of the bilateral cells (61.9 %), so a type's `36` rows sum below its `34` row — `34` counts every clock type its cells contact. Gated to reconcile over the full edge set of `37`, per volume.

**Tables.** `30` top-5 per clock type, `31` the 132-edge basis,
`32` top-5 bilateral cells per clock type per dataset, `33` per
clock type summary, `34` the deduplicated types with symmetry,
`35` the per-cell symmetry behind `34`, `36` the requested
type-by-clock-type symmetry summary, `37` its per-volume detail,
`38` every edge with its within-clock rank by synapses and by
coverage — all in
`data/clock-upstream-2hop/bilateral/enrichment/tables/`.

**Provenance.** DROCAT `e83097109a5976fc45406ad6981ff9b4b44a5e10`, dirty=False;
script `analysis/228_clock_upstream_enrichment.py`.

# 192 — all photoreceptor → clock → DN → leg-MN paths  (2026-11-02)

**Question.** The `191` summary is aMe12-specific. The user asks for the
full photoreceptor→clock→MN set, including paths not mediated by aMe12.
Compose the FM-shared photo→clock lanes (photo + OCG) with the typed MCNS
clock→DN→leg-MN chains under Glut=I.

**Answer.** **2,747** FM-shared photo→clock paths: **671 aMe12** and
**2,076 non-aMe12**. Composed with **6,138** BANC-supported clock→DN→MN
chains they yield **538,560 type-level combinations**: 132,858 aMe12 and
**405,702 non-aMe12**. Under Glut=I, **no shared photo path is strict
ACh-only end-to-end**; only 4 OCG photo→clock paths are strict ACh-only, and
none pairs with an ACh-only typed clock→DN→MN chain.

**Script.** `analysis/192_all_photo_clock_MN_paths.py`
**Data.** `data/clock-paths-32types/aMe12-masking/all-photo-clock-MN/`
**Full composite.** `data/processed/clock_ame12_glutI/all_photo_clock_MN_composite.csv`
**Provenance.** DROCAT `e087fd53ecec2d6a3945ea92f3308dbcb0db7258`, clean.

## Photo → clock paths

| lane/source | paths | aMe12 | non-aMe12 | strict ACh | E-compatible | mixed |
|---|---:|---:|---:|---:|---:|---:|
| R1-6 | 1,025 | 250 | 775 | 0 | 95 | 930 |
| R8 | 468 | 262 | 206 | 0 | 88 | 375 |
| R7 | 259 | 152 | 107 | 0 | 67 | 192 |
| HBeyelet | 102 | 0 | 102 | 0 | 25 | 77 |
| OCG01b | 270 | 3 | 267 | 0 | 0 | 270 |
| OCG02c | 194 | 0 | 194 | **4** | 39 | 155 |
| OCG01f | 161 | 2 | 159 | 0 | 0 | 161 |
| OCG01e | 120 | 2 | 118 | 0 | 0 | 120 |
| OCG02a | 84 | 0 | 84 | 0 | 0 | 84 |
| OCG01d | 47 | 0 | 47 | 0 | 0 | 47 |
| OCG01a | 17 | 0 | 17 | 0 | 0 | 17 |

**Totals:** 2,747 paths; 671 aMe12; **2,076 non-aMe12**; **4 strict
ACh-only** (OCG02c→APDN3b/APDN3d/DN1a); 314 E-compatible; 2,428 mixed.
The photo→clock leg is therefore **non-aMe12-dominated**.

### Non-aMe12 relays

Top intermediate types in the 2,076 non-aMe12 paths:

**L3 527, PS280 485, MeVC5 481, aMe8 467, MeVP14 334, Cm31b 301,
MeVPMe9 282, Cm12 237, aMe3 226, MeTu1 218, Tm5c 204, aMe9 185, Cm3 180,
MeVPLo2 176, Mi15 174, aMe4 168, PS126 163, OCG01b 162, MeVP38 138,
PS281 135, MeVP15 133, L2 129, MeLo1 129, MeVPMe12 128, Dm2 122.**

R1-6 uses **L3/Dm20/MeVPMe12/aMe3/aMe8** routes; R7/R8 use
**Dm9/aMe12/aMe22/aMe23**; OCGs use **OCG01b/OCG02c** and their relays.

## Clock → DN → MN

**6,138 BANC-supported clock→DN→MN chains** (typed lane, Glut=I re-score).
Final DN NT split: **108 ACh / 19 GABA / 12 Glut / 1 unclear**. The top
connectivity DNs (DNg105, DNge079, DNg93, DNg74_b) are GABAergic, so their
leg-MN edge is inhibitory; ACh DNs include DNg100, DNge035, DNg69,
DNge049, DNb06, DNp10.

## Composite photo → clock → DN → MN

**538,560 type-level combinations** (photo path × typed chain):
132,858 aMe12; **405,702 non-aMe12**; **0 strict ACh-only**.

Top non-aMe12 circuits:

| source | clock | DN | leg MN | photo paths | typed paths | example photo | example typed |
|---|---|---|---:|---:|---:|---|---|
| R1-6 | s-CPDN3a2 | DNg100 | Acc. ti flexor | 96 | 100 | `R1-6->L3->Dm20->MeVPMe12->aMe3->aMe8->s-CPDN3a2` | `s-CPDN3a2->DN1pA->s-CPDN3cd1->SMP598->SMP702m->SIP136m->GNG581->DNg100` |
| R1-6 | s-CPDN3a2 | DNg105 | Acc. ti flexor | 96 | 100 | same | `s-CPDN3a2->SLP460->APDN3c->AVLP571->CL211->GNG007->DNg105` |
| R1-6 | s-CPDN3a2 | DNg93 | Sternotrochanter | 96 | 100 | same | `s-CPDN3a2->DN1pA->s-CPDN3cd1->SMP598->SMP702m->SIP136m->DNg93` |
| R1-6 | s-CPDN3a2 | DNg74_a | ltm2-femur | 96 | 100 | same | `s-CPDN3a2->SLP460->DN1pC->SMP083->SMP482->VES088->GNG013->DNg74_a` |
| R1-6 | s-CPDN3d3 | DNg100 | Acc. ti flexor | 84 | 100 | `R1-6->L3->Dm20->MeVPMe12->aMe3->aMe8->s-CPDN3d3` | `s-CPDN3d3->...->DNg100` |

The non-aMe12 top groups are R1-6→s-CPDN3a2 (96 photo paths) and
R1-6→s-CPDN3d3 (84). aMe12 groups are in `07_aMe12_top200.csv`; the native
FAFB aMe12 all-ACh subset is in `191` (8,552 pairs) and must not be mixed
with this shared-lane composite.

## By clock type

`09_by_clock_summary.csv` splits the 2,747 photo paths and 6,138 chains
across the 32 clock labels. Per-clock `photo_chain_combos` (photo paths ×
chains) sum to **538,560**; per-clock typed clock→DN paths from `190` sum to
**41,472**. All 32 clocks receive photo input; **31 pair with the same 198
BANC-supported (DN, MN) pairs** (10 DNs / 32 leg MNs), so per-clock
differences come from the photo leg and typed-path richness (1,181–1,400).

| clock | photo | aMe12 | non | top sources | clock→DN typed | combos |
|---|---:|---:|---:|---|---:|---:|
| DN1pC | 178 | 32 | 146 | R1-6(82); R8(35) | 1,400 | 35,244 |
| LPN | 136 | 30 | 106 | R1-6(55); R8(29) | 1,181 | 26,928 |
| DN1pB | 130 | 38 | 92 | R8(74); OCG02c(16) | 1,400 | 25,740 |
| s-CPDN3a2 | 130 | 23 | 107 | R1-6(115); R8(5) | 1,400 | 25,740 |
| s-CPDN3d3 | 127 | 19 | 108 | R1-6(101); OCG02c(10) | 1,366 | 25,146 |
| s-LNv | 114 | 3 | 111 | R1-6(74); R7(20) | 1,342 | 22,572 |
| s-CPDN3bd1 | 113 | 53 | 60 | R8(48); R1-6(38) | 1,316 | 22,374 |
| s-CPDN3c2 | 110 | 42 | 68 | R1-6(33); OCG02c(21) | 1,253 | 21,780 |
| DN1pD | 108 | 48 | 60 | R1-6(31); R7(21) | 1,233 | 21,384 |
| APDN3a | 101 | 12 | 89 | R1-6(41); R7(12) | 1,328 | 19,998 |
| DN2 | 27 | 0 | 27 | HBeyelet(12); R7(5) | 1,354 | 5,346 |
| l-LNv | 27 | 0 | 27 | R1-6(8); R7(5) | 0 | 0 |
| LNd_CRY- | 22 | 12 | 10 | R1-6(8); R8(5) | 1,400 | 4,356 |

Full 32-row table with top non-aMe12 relays: `09_by_clock_summary.csv` and
the deliverable README. **l-LNv is the exception**: 27 photo paths (all
non-aMe12) but no typed clock→DN path in the `190` lane, hence no chain.
**aMe12 is a minority for every clock**: absent for DN2 and l-LNv, lowest
for s-LNv (3/114, 2.6 %) and highest for LNd_CRY- (12/22, 54.5 %) and
s-CPDN3bd1 (53/113, 46.9 %); non-aMe12 outnumbers aMe12 in all 32.
**R1-6 is the top photo source for 23 clocks**; OCG01b leads for 6, R8 for
DN1pB/s-CPDN3bd1, and HBeyelet for DN2. Recurrent non-aMe12 relays are
L3 / aMe8 / PS280 / MeVC5; private themes are aMe9 (DN1pC, LPN), MeVPMe13
(s-LNv), MeVPaMe2 (APDN3a), MeVP38/Cm34 (DN1a) and SLP364 (DN2).

## Rule 1: ignore clock and premotor I/E

Per the user, clock-neuron and premotor transmitter calls are **annotation
only**, not filters. The connectivity summary is
`08_connectivity_summary.csv`: **2,747** photo→clock paths (**671 aMe12 /
2,076 non-aMe12**), **6,138** BANC clock→DN→MN chains, **538,560**
composite rows (**132,858 aMe12 / 405,702 non-aMe12**). The E/I columns and
all-ACh counts in `05_summary.csv` are annotation only; DN NT is reported
separately in `191` and is not used to select paths.

## Caveats

- The composite is a **type-level composition** of two stored legs, not a
  continuous bodyId path. Photo→clock is FM-shared; clock→DN→MN is MCNS.
- The shared photo lane has unresolved edges: only 4 strict ACh-only OCG02c
  paths; the native FAFB aMe12 lane is richer and is the basis of the `191`
  all-ACh subset. Do not mix the two sets.
- DN NT is the MCNS consensus majority; individual cells can differ.
- BANC support is the DN→MN edge; the clock→DN leg is MCNS.
- Glut=I: glutamate, GABA and histamine are inhibitory.
- Top-k 100 per pair is certified but not exhaustive; no receptor sign or
  physiology is modeled.

## Literature

- **Tang et al. 2022.** *An extra-clock ultradian brain oscillator sustains
  circadian timekeeping.* **Sci Adv** 8:eabo5506.
  [DOI](https://doi.org/10.1126/sciadv.abo5506).
- **Reinhard et al. 2024.** *Synaptic connectome of the Drosophila circadian
  clock.* **Nat Commun** 15:10392.
  [DOI](https://doi.org/10.1038/s41467-024-54694-0).
- **Jiang et al. 2025.** *Regulation of pre-dawn arousal in Drosophila by a
  pair of trissinergic descending neurons…* **Curr Biol** 35:1750–1764.e3.
  [DOI](https://doi.org/10.1016/j.cub.2025.02.056).
- **Namiki et al. 2018.** *The functional organization of descending
  sensory-motor pathways in Drosophila.* **eLife** 7:e34272.
  [DOI](https://doi.org/10.7554/eLife.34272).
- **Cheong et al. 2026.** *Organization of circuits linking descending input
  to motor output in the Drosophila male adult nerve cord.* **eLife**
  13:e96084. [DOI](https://doi.org/10.7554/eLife.96084).
- **Bidell et al. 2024.** *Photoreceptors for immediate effects of light on
  circadian behavior.* **iScience** 27:109819.
  [DOI](https://doi.org/10.1016/j.isci.2024.109819).
- **Rieger et al. 2003.** *Cryptochrome, compound eyes, Hofbauer-Buchner
  eyelets, and ocelli play different roles in the entrainment and masking
  pathway…* **J Biol Rhythms** 18:377–391.
  [DOI](https://doi.org/10.1177/0748730403256997).
- **Shang et al. 2008.** *Light-arousal and circadian photoreception
  circuits intersect at the large PDF cells.* **PNAS** 105:19587–19594.
  [DOI](https://doi.org/10.1073/pnas.0809577105).

## Outputs

- `data/clock-paths-32types/aMe12-masking/all-photo-clock-MN/README.md`
- `tables/01_photo_clock_paths.csv` (2,747 paths)
- `tables/02_photo_clock_summary.csv` (11 lane/source rows)
- `tables/03_clock_DN_MN_chains.csv` (6,138 BANC chains)
- `tables/04_photo_clock_MN_top200.csv`
- `tables/05_summary.csv`
- `tables/06_non_aMe12_top200.csv`
- `tables/07_aMe12_top200.csv`
- `tables/08_connectivity_summary.csv` (rule-1 connectivity metrics)
- `tables/09_by_clock_summary.csv` (per-clock 32-row summary)
- `data/processed/clock_ame12_glutI/all_photo_clock_MN_composite.csv`
  (538,560 rows)
- `manifest.json`

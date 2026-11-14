# 191 — Glut = inhibitory: photoreceptor → clock → DN → MN summary  (2026-11-02)

**Question.** Apply the user's convention that **glutamate is inhibitory in
Drosophila** and re-summarize the complete photoreceptor → clock → DN → MN
circuit. Re-score the aMe12 photo→clock leg, the typed multi-hop clock→DN
leg, and the MCNS DN→leg-MN leg; then identify the circuits that remain
all-excitatory and the majority that are mixed/inhibitory.

**Answer in one line.** Under Glut=I the circuit is overwhelmingly
mixed/inhibitory. Only **294 / 19,074** aMe12 photo→clock paths and
**490 / 41,472** typed clock→DN paths are strict ACh-only. Most
BANC-supported leg-MN-driving DNs are GABAergic/glutamatergic, so the final
DN→MN leg is usually inhibitory. A small all-ACh composite survives:
**8,552 type-level combinations across 6 clocks, 4 ACh DNs and 25 leg-MN
types**.

**Script.** `analysis/191_glut_i_circuit_summary.py`
**Data.** `data/clock-paths-32types/aMe12-masking/glut-inhibitory/`
**Full tables.** `data/processed/clock_ame12_glutI/`
**Provenance.** DROCAT `e087fd53ecec2d6a3945ea92f3308dbcb0db7258`, clean.
Upstream: aMe12 lanes from `188` (inputs `7482f314` / `5727693e` /
`d46f7857`), typed clock→DN from `190` (MCNS `e087fd53`), DN→MN from `189`.

## Convention

- **E = acetylcholine only.**
- **I = glutamate, GABA, histamine.**
- M = dopamine, serotonin, octopamine, tyramine.
- U = unknown / missing.
- `strict_ACh` = every edge ACh; `E_compatible` = all known edges ACh with
  unknown allowed; `mixed_I` = at least one I edge.
- DN→MN sign = the presynaptic DN's MCNS `consensusNt` majority.

This corrects the earlier `188`/`190` "strict all-E" counts, which treated
glutamate as excitatory and are not the Glut=I interpretation.

## Stage counts

| Stage | Total | Strict ACh-only | E-compatible | Mixed I |
|---|---:|---:|---:|---:|
| aMe12 photo → clock | 19,074 | **294** | 995 | 17,728 |
| typed clock → DN (MCNS) | 41,472 | **490** | 505 | 40,937 |

- **Photo→clock strict ACh-only:** FAFB R7/R8 **283** (360 E-compatible);
  R1-6 FAFB **9**; every shared/MCNS lane **0**. By clock: s-LNv 59,
  s-CPDN3e2 32, APDN3b 27, l-LNv 21, DN2 14, s-CPDN3d3 13,
  LNd_CRY+_ITP+ 13, 5th-LNv 13, s-CPDN3e1 12, DN1pD 12.
- **Clock→DN strict ACh-only by target:** DNge079 79, DNp48 71, DNpe048 68,
  DNg105 54, DNg93 40, DNg108 30, DNg100 29, DNg74_b 29, DNge035 23,
  DNge049 22, DNg74_a 21, DNpe033 14, DNp25 7, DNp10 3.

## DN → leg-MN neurochemistry

Of **676** BANC-supported DN→MN type pairs:

| DN NT | sign | DN types |
|---|---|---:|
| acetylcholine | **E** | 108 |
| GABA | **I** | 19 |
| glutamate | **I** | 12 |
| unclear | U | 1 |

The strongest connectivity DNs are **GABAergic** — DNg105, DNge079, DNg93,
DNg74_b, DNg108, DNg74_a — so their BANC-supported leg-MN edges are
**inhibitory**. ACh DNs with BANC-supported leg MNs are led by DNg100 (19 MN
types), DNge035 (19), DNg69 (13), DNge049 (12), DNb06 (11), DNp10 (11),
DNge073 (11), DNg54 (10), DNge148 (10), DNg16 (10).

## Surviving all-ACh composite circuits

A composite is all-ACh only if the aMe12 photo→clock leg, the clock→DN leg
and the DN→MN edge are all ACh, and the DN→MN edge is BANC-supported.
That leaves **8,552 type-level combinations** across:

- **6 clocks:** 5th-LNv, LNd_CRY+, LNd_CRY+_ITP+, LNd_CRY-, l-CPDN3, LPN.
- **4 ACh DNs:** DNg100, DNge035, DNge049, DNp10.
- **25 leg-MN types.**

Top per-MN combinations:

| clock | ACh DN | aMe12 strict paths | typed strict paths | composite per MN | example |
|---|---|---:|---:|---:|---|
| 5th-LNv | DNge049 | 12 | 9 | **108** | `R8->Cm11d->MeVPLo2->aMe12->5th-LNv` + `5th-LNv->SMP168->CL359->DNp44->AN08B053->DNge148->DNge049` |
| LNd_CRY+_ITP+ | DNge035 | 12 | 5 | **60** | `R8->Cm11d->MeVPLo2->aMe12->LNd_CRY+_ITP+` + `LNd_CRY+_ITP+->LNd_CRY+->SLP442->pC1_15c->AVLP717m->CL310->DNge035` |
| 5th-LNv | DNg100 | 12 | 4 | 48 | `5th-LNv->...->DNg100` |
| l-CPDN3 | DNg100 | 7 | 6 | 42 | `R8->Dm9->aMe12->l-CPDN3` + `l-CPDN3->SMP527->CL131->CL053->CB4105->DNg100` |
| LNd_CRY+ | DNg100 | 3 | 13 | 39 | `R8->aMe12->SMP238->SMP253->SMP512->LNd_CRY+` |
| LNd_CRY- | DNge035 | 4 | 6 | 24 | `R8->Dm9->aMe12->l-CPDN3->LHPV5i1->LNd_CRY-` + `LNd_CRY-->SMP726m->pC1_15c->VES204m->CL264->GNG543->DNge035` |

The dominant circuits are **not** all-excitatory: 17,728 aMe12 photo→clock
paths and 40,937 clock→DN paths are mixed/I, and most BANC-supported DNs are
GABA/Glut. In particular, the `190` top chains to **DNg105, DNge079, DNg93
and DNg74_b** are not all-excitatory under Glut=I — those DNs are GABAergic,
so their final leg-MN edge is inhibitory. The all-ACh subset is the ACh-DN
subset above.

**l-LNv** has 21 strict ACh-only aMe12 paths but no BANC-supported typed
chain in this run, so it does not enter the composite table.

## Caveats

- The composite is a **type-level composition** of stored legs, not a
  continuous bodyId path. The typed clock→DN leg is validated by layered
  bodyId reachability; the aMe12 leg is type-level.
- DN NT is the MCNS `consensusNt` majority per type; individual cells can
  differ. GABA and Glut are both I; ACh is E; unclear is U.
- BANC support is the DN→MN direct edge; the clock→DN leg is MCNS.
- Top-k 100 per pair is certified but not exhaustive.
- No receptor sign or physiology is modeled.

## Literature

- **Tang M, Cao LH, Yang T, … Luo DG (2022).** *An extra-clock ultradian
  brain oscillator sustains circadian timekeeping.* **Sci Adv** 8:eabo5506.
  [DOI](https://doi.org/10.1126/sciadv.abo5506).
- **Reinhard N, … Zandawala M (2024).** *Synaptic connectome of the
  Drosophila circadian clock.* **Nat Commun** 15:10392.
  [DOI](https://doi.org/10.1038/s41467-024-54694-0).
- **Jiang R, Tian Y, Yuan X, Guo F (2025).** *Regulation of pre-dawn arousal
  in Drosophila by a pair of trissinergic descending neurons of the visual
  and circadian networks.* **Curr Biol** 35:1750–1764.e3.
  [DOI](https://doi.org/10.1016/j.cub.2025.02.056).
- **Namiki S, … Card GM (2018).** *The functional organization of descending
  sensory-motor pathways in Drosophila.* **eLife** 7:e34272.
  [DOI](https://doi.org/10.7554/eLife.34272).
- **Cheong HSJ, … Card GM (2026).** *Organization of circuits linking
  descending input to motor output in the Drosophila male adult nerve cord.*
  **eLife** 13:e96084. [DOI](https://doi.org/10.7554/eLife.96084).
- **Bidell D, … Selcho M (2024).** *Photoreceptors for immediate effects of
  light on circadian behavior.* **iScience** 27:109819.
  [DOI](https://doi.org/10.1016/j.isci.2024.109819).
- **Rieger D, Stanewsky R, Helfrich-Förster C (2003).** *Cryptochrome,
  compound eyes, Hofbauer-Buchner eyelets, and ocelli play different roles
  in the entrainment and masking pathway…* **J Biol Rhythms** 18:377–391.
  [DOI](https://doi.org/10.1177/0748730403256997).
- **Shang Y, Griffith LC, Rosbash M (2008).** *Light-arousal and circadian
  photoreception circuits intersect at the large PDF cells.* **PNAS**
  105:19587–19594. [DOI](https://doi.org/10.1073/pnas.0809577105).

## All-photo extension (192)

`192` removes the aMe12 filter and composes the FM-shared photo→clock lanes
(photo + OCG) with the same typed clock→DN→MN chains: **2,747**
photo→clock paths (**671 aMe12 / 2,076 non-aMe12**) and **538,560**
composite type-level rows (**132,858 aMe12 / 405,702 non-aMe12**). Under
Glut=I **0** of the shared-lane composites are strict ACh-only; only 4
OCG02c photo→clock paths are strict ACh-only. Non-aMe12 relays dominate
(L3, PS280, MeVC5, aMe8, MeVP14, Cm31b, …). The `191` 8,552 all-ACh subset
uses the native FAFB aMe12 lane, not the shared photo lane. See
`records/2026-11-02_type_mapper-photo-clock-MN/`.

## Outputs

- `data/clock-paths-32types/aMe12-masking/glut-inhibitory/README.md`
- `tables/01_aMe12_lane_summary.csv`
- `tables/02_aMe12_clock_summary.csv`
- `tables/03_typed_clock_DN_summary.csv`
- `tables/04_DN_MN_NT.csv` (676 BANC-supported type pairs with DN NT)
- `tables/05_allACh_composite_top200.csv`
- `tables/06_summary.csv`
- Full `data/processed/clock_ame12_glutI/` (`ame12_paths_glutI.csv`,
  `typed_paths_glutI.csv`, `dn_mn_glutI.csv`, `allACh_composite.csv`)
- `manifest.json`

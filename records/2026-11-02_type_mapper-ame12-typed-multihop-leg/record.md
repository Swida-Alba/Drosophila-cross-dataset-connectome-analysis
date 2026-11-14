# 190 — typed-lane multi-hop clock → DN → leg motor (MCNS)  (2026-11-02)

**Question.** The direct-edge scan in `189` left the clock → BANC-supported
leg-MN-driving DN link unresolved. Can DROCAT's **typed lane** find multi-hop
MCNS paths from the 32 clock labels to the exact DN types that have
BANC-supported leg-motor outputs, and which of those paths are all-excitatory?

**Answer in one line.** Yes. The typed lane found **41,472** paths
(**41,459** multi-hop), **19,323 strict all-excitatory**, and **6,138
BANC-supported clock → DN → leg-MN chains**, covering **31 clocks, 10 DNs and
32 leg-MN types**.

**Script.** `analysis/190_ame12_typed_multihop_to_leg.py`
**Run.** `data/processed/clock_network_32types_paths/clock_to_legDN_typed_v1/MCNS/`
**Provenance.** DROCAT `e087fd53ecec2d6a3945ea92f3308dbcb0db7258`, clean.
Parent inputs: 32-type paths `7482f314`; photo→descending bridge `5727693e`
(dirty in its own record); 183/187 upstream `d46f7857`.

## Method

- **Dataset:** `male-cns:v1.0` (contains the VNC).
- **Sources:** the 32 canonical clock labels (custom bodyId groups from the
  32-type LabelMapper).
- **Targets:** the top 10 DNs by BANC-supported leg-MN weight plus the exact
  direct partners `DNp25`, `DNp48`, `DNpe033`, `DNpe048` — **14 targets**.
- **Typed lane:** `CorridorDeepDive.py --type-pruned --per-pair-scope`
  (Lt + 2, hard cap 14, discovery cap 10), simple revisit, exact realized
  `min_ratio_adj > 1 %`, ≥3 synapses, strongest-first `--type-top-k 100`,
  no full-scope second round.
- **Completeness:** 448 source-target pairs; **400 certified** at top-100,
  **34 exhausted**, **14 no_path**. `topk_certified=true`,
  `topk_approximate=false`, `time_capped=false`, **0 phantoms**,
  `filter_complete=true`. `type_pruned_complete=false` is expected in top-k
  mode; the top-k itself is certified per pair.
- **Join:** each typed clock→DN path is joined to the MCNS DN→leg-MN table
  from `189`; BANC support is the direct BANC DN→MN edge from that table.
  The typed path is type-level, validated by layered bodyId reachability; the
  lane writes no bodyId witness rows.

## Results

| metric | count |
|---|---:|
| typed paths | **41,472** |
| multi-hop paths | **41,459** |
| strict all-E paths | **19,323** |
| E-compatible paths | **19,676** |
| path × leg-MN rows | 961,668 |
| clock → DN → MN chains | 9,641 |
| BANC-supported chains | **6,138** |
| unique paths with BANC DN→MN support | 30,928 |
| clocks with BANC chains | **31 / 32** |
| DNs with BANC chains | **10** |
| leg-MN types | **32** |

The one clock without a BANC-supported chain is **l-LNv**. The 10
BANC-supported DNs are **DNg100, DNg105, DNg108, DNg74_a, DNg74_b, DNg93,
DNge035, DNge049, DNge079, DNp10**; each is reached from 31 clocks.

### Top clock → DN pairs

| clock | DN | paths | hops | strict all-E | E-compatible | best min adj |
|---|---|---:|---:|---:|---:|---:|
| LNd_CRY+_ITP+ | DNp48 | 100 | 2–4 | 97 | 97 | 3.51 % |
| 5th-LNv | DNp48 | 100 | 2–4 | 96 | 96 | 3.39 % |
| DN1pA | DNpe048 | 100 | 2–4 | 96 | 96 | 7.21 % |
| DN2 | DNpe048 | 100 | 4–5 | 96 | 96 | 2.59 % |
| l-CPDN3 | DNpe033 | 100 | 3–5 | 95 | 96 | 4.34 % |
| APDN3c | DNpe033 | 100 | 4–5 | 94 | 94 | 2.69 % |
| DN1a | DNp48 | 100 | 3–5 | 84 | 94 | 4.82 % |
| LNd_CRY+ | DNp48 | 100 | 3–4 | 94 | 94 | 3.16 % |
| LNd_CRY+_ITP+ | DNpe048 | 100 | 2–4 | 94 | 94 | 6.52 % |
| 5th-LNv | DNpe048 | 100 | 2–4 | 93 | 93 | 6.08 % |
| s-CPDN3a1 | DNpe033 | 100 | 2–4 | 93 | 93 | 4.86 % |
| s-CPDN3a2 | DNpe048 | 100 | 3–4 | 93 | 93 | 4.08 % |

### Top BANC-supported chains

| clock | DN | leg MN | paths | hops | strict all-E | example path |
|---|---|---|---:|---:|---:|---|
| DN1pA | DNge035 | Acc. ti flexor MN | 100 | 6–7 | 77 | `DN1pA->5th-LNv->s-CPDN3d1->DN1pE->SMP083->SMP482->VES088->DNge035` |
| 5th-LNv | DNge035 | Acc. ti flexor MN | 100 | 5–6 | 73 | `5th-LNv->s-CPDN3d1->DN1pE->SMP083->SMP482->VES088->DNge035` |
| l-CPDN3 | DNg74_b | Acc. ti flexor MN | 100 | 6–7 | 42 | `l-CPDN3->SMP529->SMP093->SIP109m->SIP133m->CL215->DNp23->DNg74_b` |
| LNd_CRY+_ITP+ | DNge035 | Acc. ti flexor MN | 100 | 5–6 | 52 | `LNd_CRY+_ITP+->s-CPDN3d1->DN1pE->SMP083->SMP482->VES088->DNge035` |
| s-LNv | DNge035 | Acc. ti flexor MN | 100 | 7–8 | 73 | `s-LNv->SLP316->DN1pA->s-CPDN3d2->SMP346->SMP083->SMP482->VES088->DNge035` |

The same DN→MN target is reached through multiple leg motor types (Ti flexor,
Ti extensor, Tr flexor, Sternotrochanter, Sternal anterior/posterior rotator,
Tergotr., Acc. ti flexor, ltm1-tibia, …), so the chain table has 9,641 rows
for 6,138 BANC-supported type chains.

## Relation to `189`

`189` scanned **direct edges only** and found no route with BANC support on
both legs. The typed lane finds the missing **multi-hop** clock → DN leg:
**6,138 BANC-supported chains**, including strict all-E routes. The direct-edge
conclusion therefore applies to depth-1 only; this is the multi-hop answer.

## Caveats

- The typed lane writes **type-level paths validated by layered bodyId
  reachability**, not bodyId witness rows. BodyId confirmation of the top
  chains is the next step.
- The custom clock groups are not fully disjoint: `5th-LNv` and
  `LNd_CRY+_ITP+` share two MCNS cells. The path table has 41,472 rows;
  **36,144** unique paths have at least one MCNS leg-MN target in the join.
- BANC support here is the **DN → leg-MN** direct support from `189`, not a
  BANC multi-hop clock → DN path. A BANC typed-lane run is the next
  cross-volume check.
- `strict_all_E` is type-level NT consensus (ACh/Glut); it is not a receptor
  sign or a physiological claim.
- Top-k 100 per pair is certified but not exhaustive. The exhaustive typed
  mode remains available if a pair's top-100 is insufficient.

## Next steps

1. **BodyId confirmation.** Re-run the top chains at bodyId level (or use the
   typed lane's layered witnesses) to retain the actual clock, DN and leg-MN
   bodyIds.
2. **BANC typed multi-hop.** Run the same typed query on `banc_v888`; compare
   the clock → DN multi-hop pairs and retain BANC-supported chains at both
   legs.
3. **aMe12 link.** Join these chains to the aMe12/photo→clock results in
   `188`: aMe12 → 5th-LNv/LNd_CRY+_ITP+/l-CPDN3 → DNge035/DNg74_b → leg MNs
   is the candidate composite circuit.
4. **Experimental check.** VT-Kir aMe12 + pan-clock; lights-on startle;
   calcium imaging of the candidate clock, DN and leg-MN types; optogenetic
   activation of the candidate DN→MN pairs.

## Literature

- **Tang et al. 2022.** *An extra-clock ultradian brain oscillator sustains
  circadian timekeeping.* **Sci Adv** 8:eabo5506.
  [DOI](https://doi.org/10.1126/sciadv.abo5506). The xCEO paper; the
  aMe12/VT-Kir identity is the user's anchor, not a main-text sentence.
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
- **Shang et al. 2008.** *Light-arousal and circadian photoreception circuits
  intersect at the large PDF cells.* **PNAS** 105:19587–19594.
  [DOI](https://doi.org/10.1073/pnas.0809577105).

## Glut=I correction (191)

The strict all-E counts above use Glut=E. Under Glut=I, **490 / 41,472**
typed paths are strict ACh-only and **505** E-compatible; **8,552**
type-level all-ACh composites survive (6 clocks, 4 ACh DNs, 25 MNs). The
top DNg105/DNge079/DNg93/DNg74_b chains are GABAergic and are **not**
all-excitatory under Glut=I. See
`records/2026-11-02_type_mapper-ame12-glut-inhibitory/`.

## Outputs

- `data/clock-paths-32types/aMe12-masking/leg-circuit/typed-multihop/README.md`
- `tables/01_typed_paths_top200.csv`
- `tables/02_typed_clock_DN_summary.csv` (434 clock→DN rows)
- `tables/03_typed_clock_DN_legMN_top200.csv`
- `tables/04_typed_top_chains.csv` (top 50)
- Full `01_typed_paths_path_legMN.csv` (961,668 rows) and
  `03_typed_clock_DN_legMN.csv` (9,641 rows) in
  `data/processed/clock_network_32types_paths/clock_to_legDN_typed_v1/MCNS/summary/`
- Raw typed run in `data/processed/clock_network_32types_paths/clock_to_legDN_typed_v1/MCNS/{discovery,production}/`
- `manifest.json`

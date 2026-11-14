# 189 — aMe12/photo→clock→DN circuits extended to MCNS descending → leg motor  (2026-11-02)

**Question.** The anchor remains the user's experiment: **aMe12 VT-Kir +
pan-clock silencing abolishes the morning lights-on startle**. `188` maps the
aMe12 → clock → DN-family input side. This run adds the VNC output side:

1. Which **FM-shared (FAFB+MCNS) photo→clock→DN family** circuits exist?
2. Which **MCNS descending→leg-motor** circuits correspond to them?
3. Which of those edges are **BANC-supported**?

**Answer in one line.** The FM-shared photo→clock→DN families and the
MCNS/BANC DN→leg-MN circuits both exist — **316** FM-shared triples and
**676** BANC-supported MCNS DN→leg-MN type pairs — but **no continuous
photo→clock→DN→leg-MN chain has BANC support on both legs**. Of 41 exact
MCNS clock→DN→leg-MN routes, **26** have BANC clock→DN, **1** has BANC
DN→MN, and **0** have both.

**Script.** `analysis/189_ame12_descending_to_leg.py`
**Data.** `data/clock-paths-32types/aMe12-masking/leg-circuit/`
**Provenance.** The 189 run used DROCAT
`e087fd53ecec2d6a3945ea92f3308dbcb0db7258`, clean. Inputs were produced under
`7482f31451ecb26dc589f0e614f5d7e343247038` (32-type paths), `5727693e040e49e83452dec99864406e3e469893`
(photo→descending bridge; `drocat_dirty: true` in its record), and
`d46f785733c510b0b2a075549cf9bcff6b1291d1` (183/187 upstream tables).

## Datasets and scope

- FAFB `flywire_FAFB_v783` is **brain-only**; MCNS `male-cns:v1.0` and BANC
  `banc_v888` contain the VNC.
- FM-shared unit: `(photo source, first clock, DN family)` present in both
  FAFB and MCNS in the stored bridge census
  (`clock_bridge_shared.csv`, `shared_fm == True`). This is a **bridge
  triple**, not a continuous bodyId path.
- MCNS DN→leg MN: direct MCNS cache edges at ≥3 synapses; leg MNs are
  `superclass == "vnc_motor"` with `somaNeuromere` T1/T2/T3.
- BANC support: a direct BANC edge at ≥3 between the same DN type and the
  MCNS-mapped leg-MN type (`manc_cell_type` / `malecns_cell_type`), never a
  BANC path run.
- Exact clock→DN→leg-MN: direct MCNS clock→DN and DN→MN edges at ≥3, joined
  at DN type and MN type, restricted to the FM-shared `(clock, family)`
  pairs. This is exact at the type/direct-edge level, but not a multi-hop
  continuous path.

## Results

### Tier 1 — FM-shared photo→clock→DN families

**316** triples across **7** families (`DN_other, DNc, DNd, DNg, DNge,
DNp, DNpe`). **158** have BANC support (`BANC > 0`) and **158** are
`conserved_all`. The FAFB/MCNS values are composed leg counts, not continuous
paths.

### Tier 2 — MCNS DN→leg motor

**8,164** bodyId-level edges; **2,674** family-aware DN-type→MN-type pairs
(**2,691** unique DN/MN pairs); **676** BANC-supported type pairs (**3,149**
bodyId-level edges with BANC support).
Family summary of the BANC-supported set:

| family | DN types | MN types | type pairs | MCNS weight | BANC weight | top DN | top MN |
|---|---:|---:|---:|---:|---:|---|---|
| DNg | 42 | 34 | 287 | 35,568 | 36,064 | DNg105 | Tr flexor MN |
| DNge | 59 | 31 | 257 | 23,347 | 18,873 | DNge079 | Tr flexor MN |
| DNp | 16 | 24 | 54 | 2,595 | 2,705 | DNp10 | ltm1-tibia MN |
| DN_other | 14 | 21 | 54 | 3,480 | 2,494 | DNa14 | ltm1-tibia MN |
| DNpe | 6 | 14 | 18 | 466 | 358 | DNpe045 | ltm1-tibia MN |
| DNd | 3 | 5 | 6 | 207 | 92 | DNd05 | Tr flexor MN |

The BANC-supported leg-MN vocabulary is dominated by Ti flexor, Ti extensor,
Tr flexor, ltm1-tibia, Sternal posterior/anterior rotator, Acc. ti flexor,
Sternotrochanter, Tr extensor, Pleural remotor/abductor and Tergotr./STTMm.

### Tier 3 — exact MCNS clock→DN→leg-MN routes

**41** type-level routes across **10** clock-family pairs. Exact DNs:
**DNp27, DNp31, DNp48, DNp25, DNp69, DNp101, DNpe053, DNge030**.

BANC support is split, never joint:

- **BANC clock→DN only (26 routes):** `DN1a→DNp31→DLM/DVM/leg MNs`,
  `DN1pD→DNp48→MNxm01/ps2 MN`, `DN1pE→DNp25→MNxm02`,
  `LNd_CRY+→DNp27→ps1 MN`.
- **BANC DN→MN only (1 route):**
  `APDN3b→DNp69→ltm1-tibia MN` (BANC `long_tendon_muscle_B`, weight 3).
- **BANC both: 0.**

`07_direct_clock_partner_gap.csv`: the exact direct clock→DN partners in the
gap table are **DNp25, DNp48, DNpe033, DNpe048**. **DNp25** (DN1pD/DN1pE)
and **DNp48** (LPN) have leg-MN outputs but **no BANC DN→MN support** in the
mapped vocabulary; **DNpe033/048** have **no leg-MN output**.

### Tier 4 — GF/DNp01→TTMn

MCNS DNp01→TTMn: **70 + 20** synapses; BANC DNp01→TTMn: **54 + 20**
synapses. This is the BANC-supported jump-muscle circuit, but **no direct
clock→DNp01 edge** exists in MCNS or BANC. It is a parallel light/visual
startle output, not a clock→GF chain in these data.

## Conclusion and caveats

- The FM-shared photo→clock→DN family and the MCNS/BANC DN→leg-MN circuit
  both exist, but the exact **clock→DN link to the BANC-supported
  leg-MN-driving DNs** (DNg105, DNge079, DNg93, …) is missing from the direct
  1 % edges.
- The exact direct clock partners with leg-MN outputs (DNp25, DNp48) are not
  BANC-supported on the DN→MN leg.
- The family-level FM-shared circuit is compatible with the BANC-supported
  DNs, but the exact DN member receiving the clock input is unresolved.
- FAFB cannot provide the VNC leg; MCNS and BANC can. The bridge triple is not
  a continuous bodyId path. BANC support is support-only, not a path run.
- Anatomy and transmitter-independent connectivity, not physiology.

## Typed-lane multi-hop follow-up (190)

The direct-edge conclusion above is **depth-1 only**. `190` ran DROCAT's
typed lane (type-pruned, strongest-first top-100 per pair, per-pair scope)
on MCNS for the 32 clock labels → 14 BANC-supported DN targets. It found
**41,472** paths (**41,459** multi-hop), **19,323 strict all-E**, and
**6,138 BANC-supported clock→DN→leg-MN chains** across **31 clocks, 10 DNs
and 32 leg-MN types**. Top examples:
`DN1pA→5th-LNv→s-CPDN3d1→DN1pE→SMP083→SMP482→VES088→DNge035→leg MNs`
(77 strict all-E paths), `5th-LNv→…→DNge035` (73), and
`l-CPDN3→SMP529→SMP093→SIP109m→SIP133m→CL215→DNp23→DNg74_b` (strict all-E).
The direct-edge tables here remain the depth-1 baseline; see
`records/2026-11-02_type_mapper-ame12-typed-multihop-leg/`.

## Remaining plan

1. ~~Exact DN-target pathfinding~~ — done in `190`.
2. **BodyId confirmation** of the top typed chains.
3. **BANC typed multi-hop** on the same clock→DN target set.
4. **Experimental validation.** VT-Kir aMe12 + pan-clock; lights-on startle;
   calcium imaging of the candidate DN and leg-MN types; optogenetic
   activation of the candidate DN→MN pairs.

## Literature anchor

- **Tang M, Cao LH, Yang T, … Luo DG (2022).** *An extra-clock ultradian brain
  oscillator sustains circadian timekeeping.* **Sci Adv** 8:eabo5506.
  [DOI](https://doi.org/10.1126/sciadv.abo5506). The xCEO paper; the
  aMe12/VT-Kir identity is the user's anchor, not a main-text sentence.
- **Reinhard N, … Zandawala M (2024).** *Synaptic connectome of the Drosophila
  circadian clock.* **Nat Commun** 15:10392.
  [DOI](https://doi.org/10.1038/s41467-024-54694-0).
- **Jiang R, Tian Y, Yuan X, Guo F (2025).** *Regulation of pre-dawn arousal
  in Drosophila by a pair of trissinergic descending neurons of the visual and
  circadian networks.* **Curr Biol** 35:1750–1764.e3.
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
- **Rieger D, Stanewsky R, Helfrich-Förster C (2003).** *Cryptochrome, compound
  eyes, Hofbauer-Buchner eyelets, and ocelli play different roles in the
  entrainment and masking pathway…* **J Biol Rhythms** 18:377–391.
  [DOI](https://doi.org/10.1177/0748730403256997).
- **Shang Y, Griffith LC, Rosbash M (2008).** *Light-arousal and circadian
  photoreception circuits intersect at the large PDF cells.* **PNAS**
  105:19587–19594. [DOI](https://doi.org/10.1073/pnas.0809577105).

## Glut=I correction (191)

DN NT annotation shows many BANC-supported DNs are GABA/Glut; under Glut=I
their DN→MN edge is inhibitory. ACh DNs with BANC-supported leg MNs include
DNg100, DNge035, DNg69, DNge049, DNb06 and DNp10. See
`records/2026-11-02_type_mapper-ame12-glut-inhibitory/`.

## Outputs

- `data/clock-paths-32types/aMe12-masking/leg-circuit/README.md`
- `.../tables/01_fm_shared_photo_clock_dn_families.csv` (316)
- `.../tables/02_mcns_dn_leg_mn.csv` (8,164 bodyId edges; 2,674 type pairs)
- `.../tables/03_banc_supported_dn_leg_by_family.csv` (6 families)
- `.../tables/04_mcns_exact_clock_dn_leg_routes.csv` (41 routes)
- `.../tables/05_gf_dnp01_ttmn.csv` (4 edges)
- `.../tables/06_family_candidates.csv` (140 BANC-supported DN types)
- `.../tables/07_direct_clock_partner_gap.csv` (13 direct clock→DN rows)
- `.../manifest.json`

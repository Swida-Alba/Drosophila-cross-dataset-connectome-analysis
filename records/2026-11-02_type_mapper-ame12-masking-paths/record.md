# 188 — aMe12-anchored photo → clock → descending paths  (2026-11-02)

**Question.** The user's experimental anchor is that **aMe12 VT-Kir + pan-clock
silencing abolishes the morning lights-on startle**. Which stored 32-type paths
pass through **aMe12**, which are **all-excitatory**, and which clock and
descending-neuron endpoints do they reach?

**Answer in one line.** aMe12 is a cholinergic relay used by **19,074** stored
photo→clock / photo→descending paths; **3,616** are strict all-excitatory and
**7,024** are E-compatible (all known edges E, unresolved early edges allowed).
The strongest strict families are R7/R8→aMe12→**LNd_CRY+_ITP+**,
**l-CPDN3**, **DN1a**, **s-LNv** and **l-LNv**; R1-6→L3→Dm9→aMe12→**5th-LNv**
is the strongest R1-6 strict route. The aMe12→clock→**DNpe033/DNpe048** routes
are E-compatible (one or two unresolved early edges) and are the exact
descending endpoints in this set.

**Script.** `analysis/188_ame12_masking_paths.py`
**Data.** `data/clock-paths-32types/aMe12-masking/` (small tables, README,
manifest); full path tables in `data/processed/clock_ame12_paths/` (ignored).
**Provenance.** The aMe12 re-read ran on DROCAT
`e087fd53ecec2d6a3945ea92f3308dbcb0db7258` (clean); the stored 32-type path
tables were produced under `7482f31451ecb26dc589f0e614f5d7e343247038`
(`2026-10-31_type_mapper-clock-paths-32types`), and the 183/187 upstream
tables under `d46f785733c510b0b2a075549cf9bcff6b1291d1`. See
`provenance.json`.

## Anchor and literature

- **Tang M, Cao LH, Yang T, … Luo DG (2022).** *An extra-clock ultradian brain
  oscillator sustains circadian timekeeping.* **Sci Adv** 8:eabo5506.
  [DOI](https://doi.org/10.1126/sciadv.abo5506). The xCEO paper. Its main text
  calls the cells **xCEOs**, not aMe12; the **aMe12 / VT-Kir** identity is the
  user's experimental anchor and must be checked against the driver line, not
  read out of the paper's main text.
- **Reinhard N, … Zandawala M (2024).** *Synaptic connectome of the Drosophila
  circadian clock.* **Nat Commun** 15:10392.
  [DOI](https://doi.org/10.1038/s41467-024-54694-0). The 32-type clock
  connectome; aMe12 is a light-input relay, and the connectome's clock→DN
  output list includes the DNpe family.
- **Jiang R, Tian Y, Yuan X, Guo F (2025).** *Regulation of pre-dawn arousal in
  Drosophila by a pair of trissinergic descending neurons of the visual and
  circadian networks.* **Curr Biol** 35:1750–1764.e3.
  [DOI](https://doi.org/10.1016/j.cub.2025.02.056). DNp27 is the inhibitory
  pre-dawn arousal brake; it is the downstream counterpoint to an aMe12
  excitatory route.
- **Bidell D, … Selcho M (2024).** *Photoreceptors for immediate effects of
  light on circadian behavior.* **iScience** 27:109819.
  [DOI](https://doi.org/10.1016/j.isci.2024.109819). Lights-on masking and the
  R8/Rh5/histamine input.
- **Rieger D, Stanewsky R, Helfrich-Förster C (2003).** *Cryptochrome, compound
  eyes, Hofbauer-Buchner eyelets, and ocelli play different roles in the
  entrainment and masking pathway of the locomotor activity rhythm.*
  **J Biol Rhythms** 18:377–391.
  [DOI](https://doi.org/10.1177/0748730403256997).
- **Shang Y, Griffith LC, Rosbash M (2008).** *Light-arousal and circadian
  photoreception circuits intersect at the large PDF cells.* **PNAS**
  105:19587–19594. [DOI](https://doi.org/10.1073/pnas.0809577105). l-LNv is
  the functional anchor for light-induced arousal.

**Internal records used.** `2026-10-31_type_mapper-clock-paths-32types`
(the 32-type path production), `2026-11-02_type_mapper-clock-upstream-2hop`
(the aMe12→clock direct/2-hop tables), `2026-11-02_type_mapper-clock-upstream-2hop-inhibition-wrap`
(the E/I sign convention), `2026-11-01_type_mapper-photo-to-descending` and
`2026-11-02_photo-to-descending-preliminary-composed` (the DN lanes).

## Method

- **Inputs.** The stored 32-type lanes: R7/R8 all (FAFB/MCNS/shared),
  R1-6/HBeyelet (FAFB/MCNS/shared), photo→clock 3 % shared, OCG→clock 3 %
  shared, photo→DN 1 % FAFB/shared, and the DNpe top-3 shared lane.
- **Sign convention** (same as `187`): **E** = acetylcholine, glutamate;
  **I** = GABA, histamine; **M** = dopamine, serotonin, octopamine, tyramine;
  **U** = unknown / mixed / missing.
- **`strict_all_E`** = every edge E. **`unknown_allowed_E`** = all known edges
  E and at least one U. **`E_compatible`** = strict + unknown-allowed.
  **`mixed_E_I`** = both E and I. BANC is support-only; shared tables carry
  FAFB+MCNS consensus signs, not BANC calls.
- **No new pathfinding.** This is a re-read of the stored productions. The
  type-level composition is not a continuous bodyId path; Phase 3 below is the
  continuous check.

## Results

### Lane inventory

| lane | dataset | total paths | aMe12 paths | strict all-E | unknown-allowed E | E-compatible | mixed E/I | modulatory |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| R7_R8_all_FAFB | FAFB | 28,150 | 7,945 | **3,470** | 384 | **3,854** | 1,795 | 2,296 |
| R7_R8_all_MCNS | MCNS | 24,466 | 6,838 | 0 | 0 | 0 | 6,838 | 0 |
| R7_R8_all_shared | FAFB+MCNS | 9,335 | 2,970 | 0 | 2,204 | 2,204 | 627 | 139 |
| R1_R6_FAFB | FAFB | 186 | 44 | **25** | 0 | 25 | 1 | 18 |
| R1_R6_MCNS | MCNS | 190 | 41 | 18 | 6 | 24 | 6 | 11 |
| R1_R6_shared | FAFB+MCNS | 185 | 35 | 0 | 34 | 34 | 1 | 0 |
| photo_to_clock_3pct_shared | FAFB+MCNS | 1,854 | 664 | 0 | 606 | 606 | 58 | 0 |
| OCG_to_clock_3pct_shared | FAFB+MCNS | 893 | 7 | 0 | 0 | 0 | 7 | 0 |
| photo_to_DN_1pct_FAFB | FAFB | 1,423 | 257 | **99** | 9 | 108 | 58 | 91 |
| photo_to_DN_shared | FAFB+MCNS | 1,661 | 255 | 4 | 151 | 155 | 60 | 40 |
| photo_to_DNpe_top3_shared | FAFB+MCNS | 24 | 18 | 0 | 14 | 14 | 4 | 0 |

Totals: **19,074 aMe12 paths**, **3,616 strict all-E**, **7,024 E-compatible**,
**9,455 mixed E/I**.

### aMe12 direct clock inputs (183)

Twelve direct type edges, all **cholinergic** (agreement 1.0): FAFB
**5th-LNv** (240 synapses, 12.9 % adjusted), **LNd_CRY+_ITP+** (230, 8.5 %),
**l-CPDN3** (91, 4.7 %), **l-LNv** (91, 3.4 %), **APDN3c** (45, 1.8 %),
**DN1a** (33, 1.5 %), **s-CPDN3d3** (17, 1.6 %); MCNS **5th-LNv** (335, 11.1 %),
**LNd_CRY+_ITP+** (254, 8.1 %), **APDN3c** (59, 1.4 %), **APDN3d** (47, 1.4 %),
**DN1a** (46, 1.5 %). The direct aMe12→5th-LNv edge is the strongest; the
2-hop aMe12→aMe22→5th-LNv route is stronger still (FAFB 576 synapses, 41.7 %
adjusted; MCNS 789, 48.7 %).

### Strict all-excitatory route families

Counts are per first clock after aMe12 in the R7/R8 FAFB lane unless stated.

| first clock | aMe12 paths | strict all-E | example strict path |
|---|---:|---:|---|
| **LNd_CRY+_ITP+** | 1,468 | **927** | `R8->Dm9->aMe12->LNd_CRY+_ITP+` |
| **l-CPDN3** | 863 | **600** | `R7->aMe12->aMe22->aMe8->l-CPDN3` |
| **DN1a** | 870 | **580** | `R7->Dm9->aMe12->aMe23->SLP184->DN1a` |
| **s-LNv** | 419 | **287** | `R7->Dm9->aMe12->aMe30->aMe4->s-LNv` |
| **l-LNv** | 127 | **84** | `R7->aMe12->l-LNv`; `R7->aMe12->aMe30->MeVPMe12->l-LNv` |
| **5th-LNv** | 1,976 | 30 | `R8->aMe12->5th-LNv` (2-edge, 12.9 %) |
| **APDN3c** | 210 | 118 | `R7->aMe12->aMe22->aMe8->APDN3c` |
| **APDN3b** | 198 | 69 | `R8->Dm9->aMe12->aMe6a->APDN3b` |

The **R1-6/HBeyelet** strict route is distinct: **25** strict paths, led by
`R1-6->L3->Dm9->aMe12->5th-LNv` (12.9 %) and
`R1-6->L3->Dm9->aMe12->LNd_CRY+_ITP+` (8.5 %).

### Descending endpoints

- **photo→DN FAFB**: 257 aMe12 paths; **99 strict all-E** (DNc **80**, DNd
  **19**); **108 E-compatible** (DNc **84**, DNd **24**).
- **photo→DN shared**: 255 aMe12 paths; **155 E-compatible** (DNc **155**);
  only **4 strict**.
- **DNpe033/DNpe048**: **18** aMe12 paths, **14 E-compatible**, **4 mixed**;
  **9** each to DNpe033 and DNpe048. Representative E-compatible routes:
  - `R1-6->L3->Dm9->aMe12->5th-LNv->s-CPDN3bd1->descending_DNpe::DNpe033`
  - `R1-6->L3->Dm9->aMe12->5th-LNv->s-CPDN3d1->descending_DNpe::DNpe048`
  - `R7->aMe12->5th-LNv->DN1pA->s-CPDN3d1->descending_DNpe::DNpe048`

  These carry one or two unresolved early edges (`U` at R1-6→L3 and/or
  Dm9→aMe12), so they are **not** strict all-E; every known downstream edge is
  E.

### Cross-volume caveat that matters

In **MCNS**, the R7/R8→relay edge is annotated **histaminergic** (I), so all
**6,838** MCNS R7/R8 aMe12 paths are mixed E/I and **none** is strict all-E.
In **FAFB**, the same prefix is E-annotated (ACh/glutamate), so 3,470 paths are
strict all-E. This is a **sign-annotation difference at the photoreceptor
edge**, not a different path set. The shared lane is E-compatible only because
its early edges are unresolved; it must not be reported as strict. BANC's
predicted NT is unreliable and is not used for the directional call.

## What this run does not claim

- It does not prove that aMe12 is the xCEO or that the VT-Kir line targets
  exactly the aMe12 bodies; that is the user's experimental anchor and needs
  driver-line confirmation.
- It does not prove that the strict all-E route is the morning startle path.
  It is an anatomical candidate ranked by path count and adjusted ratio.
- It does not establish continuous bodyId connectivity: the type-level
  composition can be phantom at the bodyId level (photo-to-descending README).
- It does not model receptor sign; glutamate is E in the primary classification
  and needs a glutamatergic-inhibitory sensitivity.
- It does not include the GF/TTMn/DLMn motor neurons; Phase 4 adds them.

## Plan to map the circuit with the connectome

1. **Type-level inventory (this run).** Freeze aMe12 as the anchor and export
   the candidate routes. Done.
2. **aMe12-anchored graph.** Build one vispath page from the candidate edges:
   photo sources → aMe12 → first clock → terminal clock/DN. Solid = strict
   all-E, dashed = unknown-allowed, red = mixed/inhibitory. Use the 32-type
   clock palette; keep BANC support as hover.
3. **BodyId-continuous validation.** Re-run DROCAT Complete Paths at the stored
   lane gates (1 % exact realized, type-simple, ≥3 synapses, top-1000/pair,
   clock relays allowed, per-pair scope `Lt+2` cap 14) with exact photo → DN
   bodyIds; keep only paths containing an aMe12 bodyId. Gate: aMe12 present,
   clock endpoints in the 32 labels, no 21-type aggregate label, BANC
   support-only. Store in `data/processed/clock_ame12_paths/bodyid/`.
4. **Efferent/motor bridge.** Map the clock→DN output to the giant-fiber
   startle circuit (GF/DNp01 → PSI/GFC4 → TTMn/DLMn/TLMn → TTM/DLM) and carry
   DNp27 as the inhibitory pre-dawn brake. The current exact DNpe033/048
   routes are the first bridge candidates; check whether they reach the GF
   pathway or a separate leg-MN route.
5. **Experimental validation.** VT-Kir aMe12 + pan-clock; lights-on startle;
   two-photon calcium imaging of aMe12, 5th-LNv, LNd_CRY+_ITP+, l-LNv and DN1a
   during lights-on; optogenetic activation of aMe12 and DNpe033/048.
6. **Store and index.** Keep the compact tables in
   `data/clock-paths-32types/aMe12-masking/`, the full path tables in
   `data/processed/clock_ame12_paths/`, this record, the artifact-index entry,
   and a small commit.

## Glut=I correction (191)

The strict all-E counts above use Glut=E. Under Glut=I (191),
**294 / 19,074** aMe12 paths are strict ACh-only and **995** are
E-compatible. See
`records/2026-11-02_type_mapper-ame12-glut-inhibitory/`.

## Outputs

- `data/clock-paths-32types/aMe12-masking/README.md`
- `data/clock-paths-32types/aMe12-masking/manifest.json`
- `tables/01_lane_summary.csv` — 11 lanes, all counts
- `tables/02_aMe12_clock_targets.csv` — paths ending at a clock type
- `tables/02b_aMe12_first_clock_targets.csv` — first clock after aMe12, all
  terminal kinds (clock, DN family, DN type)
- `tables/03_aMe12_dn_targets.csv` — DNc/DNd/DNpe033/DNpe048
- `tables/04_strict_all_E_top100.csv` — top strict examples
- `tables/05_E_compatible_top100.csv` — top E-compatible examples
- `tables/06_aMe12_upstream_l1.csv` — 183 direct aMe12→clock rows
- `tables/07_aMe12_upstream_l2_source.csv` — aMe12→via→clock
- `tables/08_aMe12_upstream_l2_via.csv` — upstream→aMe12→clock
- `tables/09_candidate_circuits.csv` — grouped source → first clock → terminal
- `data/processed/clock_ame12_paths/ame12_paths_all.csv` (19,074 rows)
- `data/processed/clock_ame12_paths/ame12_strict_all_E_paths.csv`
- `data/processed/clock_ame12_paths/ame12_E_compatible_paths.csv`

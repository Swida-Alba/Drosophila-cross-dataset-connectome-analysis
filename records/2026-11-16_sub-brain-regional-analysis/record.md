# Sub-brain regional analysis — FB, EB, optic, MB, clock, LH, AL

**Date.** 2026-11-16  **Stamp.** v1

**Question.** For the seven brain modules — FB, EB, optic lobe, MB, clock, LH, AL —
which native types belong to each, what are their direct intra-module and
upstream/downstream connections, and how do the modules connect across FAFB,
male-CNS and BANC?

**Scripts.** `analysis/269_module_inventory.py`,
`analysis/270_module_connectivity.py`,
`analysis/271_module_comparison.py`,
`analysis/272_module_figures.py`,
`analysis/273_module_user_selection_figures.py`,
`analysis/274_module_symmetry_swarm.py`,
`analysis/275_module_positions_deck.py`, and
`analysis/276_module_symmetry_ratio.py`.

**Datasets.** Brain-only FAFB (`flywire_FAFB_v783`), male-CNS
(`male-cns:v1.0`, completed brain ROI slices), BANC (`banc_v888`, brain
`OL_*`/`CB_*`/`brain_unassigned_*` neuropils). DROCAT `ba000de7`, clean.

## Method

- **Base:** directed bodyId pairs at ≥3 synapses, brain-only, bodyId autapses
  excluded. No paths; direct 1-hop only.
- **Module rules:**
  - FB: `FB*`; FAFB also `CB.FB*`.
  - EB: `ER*` ∪ `ExR*` ∪ `EPG*`.
  - MB: `KC*`.
  - LH: `LH*`.
  - optic: intrinsic optic types from the volume's own field (FAFB
    `super_class=optic` minus generic labels; MCNS `superclass=ol_intrinsic`;
    BANC `super_class=optic_lobe_intrinsic`, typed only); photoreceptors,
    visual-projection and visual-centrifugal are partners.
  - clock: the validated 32-type bodyId sets (242 / 245 / 197).
  - AL: ALPN ∪ ALLN ∪ ALIN ∪ ALON in FAFB/MCNS; the four AL Class categories
    in BANC. ORNs are upstream partners, not members.
- **`l-LNv` is clock-only**; `LHAD4a1` is AL-class and assigned to AL; no
  module overlaps remain.
- **Untyped:** excluded from native type tables, retained as an
  `UNKNOWN::<volume>` partner row.
- **Module matrix:** exclusive bodyId assignment, 7 modules + `other`; matrix
  values are synapse weight and target-module connection ratio.
- **Module figure audit:** panels 2/5 of the per-module fig1-style figures use
  aggregated canonical type-pair edges. `13_module_sweep_type_edges.csv` and
  `14_module_jaccard_audit.csv` expose the exact type-edge sets, shared counts
  and Jaccard; `15_module_mapper_coverage.csv` exposes the mapper statuses;
  `18_module_symmetry_ratio.csv` holds the bilateral edge share.
- **Symmetry:** per intra-module native type pair at bodyId weight ≥3,
  `left_ratio = left_weight / (left_weight + right_weight)` using the
  presynaptic soma side; unknown-side weight is reported separately and kept
  out of the denominator. `16` holds the pairs, `17` the module/volume summary,
  and `fig4_symmetry_violin_<module>` the seven violins.
- **Bilateral edge share:** `276` groups the surviving intra-module bodyId
  edges into canonical type edges at every t and r. A type edge is bilateral
  (shared) when its surviving presynaptic bodyIds include both soma sides; the
  share is `n_shared / n_type_edges` (count-based, not a 0.5-centred balance).
  `18` has every module/volume/axis/threshold row plus an `ALL` pooled row.
- **Deck:** `275` renders empty male-CNS scenes (native brain mesh + purple
  module ROI at 30% opacity; no neuron skeletons) and writes a 10-page A4
  portrait PPTX. MB and optic use composite sub-ROIs because the parent MB ROI
  has no mesh and the optic lobe is clearer as four neuropils (the lamina is
  excluded); clock has no single ROI and is shown on the brain envelope only.
  The final content page draws the full native brain envelope in purple at 30%
  opacity, with no ROI and no cells.

## Module inventory

| module | FAFB neurons / types | MCNS | BANC |
|---|---:|---:|---:|
| FB | 485 / 92 | 602 / 167 | 611 / 138 |
| EB | 355 / 22 | 358 / 36 | 344 / 36 |
| optic | 77,557 / 283 | 89,349 / 270 | 46,191 / 248 |
| MB | 5,177 / 10 | 4,064 / 15 | 4,552 / 18 |
| clock | 242 / 32 | 245 / 32 | 197 / 32 |
| LH | 1,158 / 281 | 2,026 / 421 | 1,111 / 291 |
| AL | 1,150 / 295 | 1,119 / 275 | 1,165 / 293 |

BANC optic is typed-only: 26,750 `Unknown` optic-intrinsic neurons are excluded.
BANC's brain-only base retains 75.1% of release synapses.

## Main results

- **Intra-module weights:** FAFB FB 105,949 / EB 259,135 / optic 22,206,068 /
  MB 383,767 / clock 14,188 / LH 193,753 / AL 1,206,568. MCNS FB 206,544 /
  EB 531,785 / optic 28,852,138 / MB 52,846 / clock 19,766 / LH 441,547 /
  AL 1,611,883. BANC FB 53,438 / EB 129,586 / optic 3,490,950 / MB 14,774 /
  clock 4,162 / LH 35,224 / AL 818,386.
- **Module matrix agreement:** nonzero-cell Jaccard 0.821 (FAFB–MCNS), 0.836
  (FAFB–BANC), 0.906 (MCNS–BANC); rank similarity 0.960 / 0.945 / 0.960.
- **Partner conservation:** canonical partner Jaccard 0.118–0.520 and rank
  similarity 0.588–0.972 across module/direction pairs; native unmapped counts
  are in `09_module_partner_conservation.csv`.
- **Region validation:** optic 280/283 (FAFB), 268/270 (MCNS), 246/248 (BANC)
  types clear the ≥0.5 expected-ROI share. FB 86/92, 158/167, 131/138; EB
  14/22, 30/36, 25/36; LH 130/281, 165/421, 100/291; MB 10/10, 1/15, 16/18;
  AL 149/295, 181/275, 151/293.
  Low LH shares reflect diffuse lateral-horn connectivity; the low MCNS MB
  share reflects its `CA`/`PED` ROI naming. The check is a validation, not a
  membership filter.

- **Symmetry:** most intra-module type pairs are balanced. BANC optic is the
  strong exception (median left ratio 0, mean 0.270; 361,817 left vs 2,433,367
  right, plus 693,362 unknown-side weight). FAFB MB is left-shifted (median
  0.571, mean 0.674); MCNS MB (mean 0.448) and BANC MB (0.428) are right-shifted.
  AL is balanced in all three volumes (mean 0.506 / 0.479 / 0.502); clock means
  are 0.466 / 0.479 / 0.516.
- **Bilateral edge share:** at t=3, FAFB/MCNS/BANC are 0.652/0.635/0.400 (FB),
  0.824/0.778/0.683 (EB), 0.643/0.646/0.321 (optic), 0.723/0.633/0.505 (MB),
  0.620/0.632/0.311 (clock), 0.510/0.491/0.239 (LH), 0.628/0.608/0.532 (AL);
  the all-module row is 0.618/0.589/0.406. Along the ratio axis the all-module
  share rises strongly (0.1 % → 20 %: 0.697→0.940 / 0.641→0.957 / 0.453→0.659),
  while the synapse axis is much flatter (t=3→100: 0.618→0.631 / 0.589→0.624 /
  0.406→0.402). Unknown-only edges remain in the denominator as non-shared.
- **Module positions:** the 10-page deck's cover is a seven-front contact sheet;
  each module page shows front and dorsal views of the empty brain + ROI mesh,
  with MCNS counts and a membership note. The FB and EB pages use the unpaired
  parent ROI; LH and AL use bilateral halves; MB uses CA/PED/lobes; optic uses
  ME/LO/LOP/AME; clock has no ROI. A final content page draws the full native
  brain envelope in purple at 30% opacity, with no ROI and no cells.

## Gates

- BodyId assignments sum to each index; clock bodyIds 242/245/197 with 32
  labels per volume.
- 8×8 matrix total equals the typed edge total; every module diagonal equals
  its intra-module weight; upstream/downstream partner shares sum to 1.
- No module overlaps; `l-LNv` appears only in clock.
- Untyped partner mass is present, not silently dropped.
- Symmetry denominators exclude unknown-side weight and report it separately;
  every type pair has left_weight + right_weight > 0.
- Symmetry-ratio rows satisfy n_shared + n_left_only + n_right_only +
  n_unknown_only = n_type_edges; every ratio is 0–1; the ALL row equals the
  per-module pooled counts at every threshold.
- Deck gates: seven scenes, zero neuron layers, native brain mesh, purple ROI
  with alpha 0.30, clock with no ROI, non-empty 9-slide PPTX.
- `verification.json` holds the gate object.

## Caveats

1. Optic is intrinsic-only; changing that boundary changes all optic rows.
2. BANC optic is typed-only; its 26,750 untyped intrinsic neurons are outside
   the native type tables.
3. AL is class-defined (ALPN/ALLN/ALIN/ALON; BANC AL Class categories). ORNs
   are partners; MCNS 25 untyped AL-class neurons and BANC 1 are excluded.
4. Native type vocabularies differ by volume; cross-volume type comparison uses
   the strict mapper and reports unmapped counts.
5. LH and MB expected-ROI validation is diffuse/ROI-name-sensitive.
6. 1-hop only; multi-hop is not included.
7. Symmetry uses presynaptic soma side; unknown-side weight is excluded from
   the ratio and reported separately. BANC optic's 693,362 unknown-side
   synapses are 19.9% of its intra-optic weight, so the right-shift is a
   known-side statement.
8. The deck's meshes are anatomical context, not membership filters. MB and
   optic use composite sub-ROIs (optic excludes the lamina); clock has no single ROI.

## Outputs

- `data/sub_brain_regional/` — README, manifest, tables/01–18, figures/fig1–4.
- `data/global_dataset_comparison/figures/fig1_user_selection_<module>.{png,svg}`
  — seven module-specific six-panel, two-row figures (row 1 synapse count, row
  2 connection ratio; panels 3 and 6 are the bilateral edge share).
- `figures/type_mapper-sub-brain-modules.pptx` — mesh-only module-position deck
  (10 slides, A4 portrait).
- `data/processed/sub_brain_regional/` — module assignments, type edges, partner
  edges and module-position scenes (ignored bulk).
- `records/2026-11-16_sub-brain-regional-analysis/` — this record,
  verification, provenance, run manifests 269–276.

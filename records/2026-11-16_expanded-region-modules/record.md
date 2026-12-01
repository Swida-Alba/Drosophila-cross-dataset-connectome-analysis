# Expanded region modules — CX, VNC and SEZ

**Date.** 2026-11-16  **Stamp.** v1

**Question.** Add three large modules — full central complex (CX), VNC and SEZ
— alongside the five non-FB/EB modules of the published seven-module lane.
The new modules are peers of optic/MB/clock/LH/AL; CX contains FB and EB, and
the old seven-module lane remains a separate, untouched product.

**Scripts.**
- `analysis/277_expanded_module_inventory.py`
- `analysis/278_expanded_module_connectivity.py`
- `analysis/279_expanded_module_comparison.py`
- `analysis/280_expanded_module_figures.py`
- `analysis/281_expanded_module_manifest.py`
- `analysis/282_expanded_module_user_selection_figures.py`
- `analysis/283_expanded_leftover_audit.py`
- `analysis/284_expanded_leftover_regions.py`

**Datasets.** FAFB `flywire_FAFB_v783` (brain), MCNS `male-cns:v1.0`,
BANC `banc_v888`. DROCAT `ba000de7`, clean.

## Decisions carried into the build

1. Full **CX** includes **EB, FB, PB, NO**; **MB is not CX** and stays its own
   module.
2. **VNC-majority** (not intrinsic-only).
3. **SEZ includes sensory afferents** (GNG-majority).
4. The existing **seven-module generation is kept** as a parallel lane.

Module membership is bodyId-exclusive. The precedence used to resolve the few
overlaps is `clock > AL > LH > MB > optic > VNC > CX > SEZ > other`. CX_FB,
CX_EB and CX_other are views inside CX, not extra top-level modules.

## Method

- **Region shares:** `0.5 × (pre in region / pre total + post in region / post
  total)`, from each volume's ROI table. FAFB/BANC ROI strings are
  `|`-separated sets; a row counts once toward a module when any token matches.
  MCNS uses exact parent tokens (`VNC`, `CX`, `GNG`) because its ROI table is
  hierarchical.
- **Type selection:** a native type enters VNC/CX/SEZ when at least half of its
  typed bodyIds are region-major (share ≥ 0.5). Selected types enter whole,
  matching the existing type-level module convention.
- **No SEZ ROI:** GNG is used and labelled as the SEZ proxy.
- **Connectivity:** 1-hop, ≥3 synapses, autapses excluded. FAFB is brain-only.
  MCNS/BANC use the published brain-only table for brain–brain edges and the
  full-volume indexed table for edges touching a VNC bodyId. This preserves the
  old diagonals while adding the VNC component.
- **CX submodules:** FB-majority CX cells → CX_FB; EB-majority → CX_EB; the
  rest → CX_other.
- **Six-panel figures:** `282` reuses the same 2-row × 3-column grammar as the
  published module figures; VNC omits the absent FAFB series and pair.

## Inventory

| module | FAFB neurons / types | MCNS | BANC |
|---|---:|---:|---:|
| optic | 77,557 / 283 | 89,349 / 270 | 46,191 / 248 |
| MB | 5,177 / 10 | 4,064 / 15 | 4,552 / 18 |
| clock | 242 / 32 | 245 / 32 | 197 / 32 |
| LH | 1,158 / 281 | 2,026 / 421 | 1,111 / 291 |
| AL | 1,150 / 295 | 1,119 / 275 | 1,165 / 293 |
| **CX** | **2,686 / 194** | **2,592 / 272** | **2,692 / 253** |
| **VNC** | **0 / 0** | **21,547 / 3,661** | **23,931 / 3,747** |
| **SEZ** | **6,629 / 1,447** | **3,145 / 709** | **4,131 / 827** |

CX submodule neurons (FAFB/MCNS/BANC): CX_FB 1,685 / 1,608 / 1,713; CX_EB
402 / 396 / 402; CX_other 605 / 588 / 572.

## Connectivity

Intra-module weight (≥3):

| module | FAFB | MCNS | BANC |
|---|---:|---:|---:|
| CX | 1,511,160 | 2,253,642 | 694,560 |
| VNC | — | 18,782,735 | 7,732,617 |
| SEZ | 3,434,789 | 2,108,800 | 728,792 |

The 9 × 9 module matrices agree as follows (nonzero-cell Jaccard / rank):
FAFB–MCNS 0.712 / 0.675; FAFB–BANC 0.675 / 0.620; MCNS–BANC 0.892 / 0.956.

CX contains the old FB/EB cells: FAFB 452 FB + 351 EB; MCNS 548 + 346; BANC
573 + 337. The old lane is kept, so both the large CX view and the original
FB/EB modules remain available.

Bilateral edge share at t=3 is CX 0.658/0.670/0.470, VNC —/0.472/0.409 and SEZ
0.536/0.512/0.363 (FAFB/MCNS/BANC); VNC has no FAFB value. `14` and panels
3/6 of the three six-panel figures carry the full curves.

## Gates

- `278`: every published module's intra-module weight reproduces the old lane
  exactly — 15/15 volume × module comparisons pass.
- FAFB has no VNC row; VNC is MCNS/BANC-only.
- No bodyId belongs to two top-level modules.
- CX∩(FB∪EB) is non-zero and recorded; CX∩VNC and CX∩SEZ are zero.
- `281`: the old seven-module files and figures are present and unchanged.
- The type-level region check passes for every selected CX/VNC/SEZ type
  (median expected share 0.76–1.00); this validates the selector, not a claim
  that every cell is confined to the ROI.

## Outputs

- `data/sub_brain_regional_expanded/` — README, manifest, tables 01–19,
  `figures/fig1_module_inventory`, `fig2_module_matrix`, `fig3_module_io`,
  `fig4_cx_submodules` and `fig1_user_selection_{CX,VNC,SEZ}` (PNG +
  editable-Arial SVG). `fig1_user_selection_optic` is copied from the
  published lane because optic membership and intra-optic edges are unchanged.
- `data/processed/sub_brain_regional_expanded/` — region shares, expanded
  bodyId assignments and module type edges (ignored bulk).
- `records/2026-11-16_expanded-region-modules/` — this record, provenance, and
  run manifests 277–281.

## Caveats

1. GNG is the SEZ proxy; no dataset has a `SEZ` ROI.
2. CX contains FB/EB; MB is not part of CX.
3. VNC is majority-VNC, not intrinsic-only; ascending/descending cells with
   VNC arbors may be included.
4. VNC has no FAFB row and no FAFB comparisons.
5. BANC's full indexed pair table drops 4,010,441 edges with an endpoint
   outside the 188,508-neuron index; BANC VNC/CX/SEZ weights are lower bounds.
6. VNC/CX/SEZ mapper coverage is weaker than the clock's. BANC VNC has 643
   conflict and 121 unmapped labels; do not quote cross-volume Jaccard without
   `12_module_mapper_coverage.csv`.
7. SEZ includes sensory afferents by decision; excluding sensory/ascending is a
   sensitivity, not this generation.

## Residual

After the eight modules, typed `other` is FAFB 44,656 (32.1%, 6,054 types),
MCNS 40,419 (22.9%, 6,087), BANC 34,778 (18.4%, 5,808). Untyped is 0 / 11,916
(6.75%) / 69,760 (37.0%). Typed leftovers are dominated by central-brain
intrinsic (FAFB 45.4%, MCNS 49.6%, BANC 57.1%), sensory (33.2% / 15.1% / 19.8%)
and visual projection (17.1% / 22.7% / 19.6%). The largest types are
photoreceptors and visual projection cells — R1-6/R8/R7 in FAFB, R1-R6 and
LC12/R7y/R8y in MCNS, R7/R8 and LC12 in BANC — which are optic partners, not
intrinsic optic members. BANC untyped is 26,750 optic-lobe intrinsic, 12,750
glia, 28,561 unknown-superclass and smaller central/VNC categories. Tables
`15`–`17` carry the full audit. Region occupancy is in `18`–`19`: typed
`other` is mostly central brain (FAFB 78.6%, MCNS 77.3%, BANC 81.7%) with an
optic-lobe component (19.5% / 17.8% / 11.7%), plus small VNC and GNG/SEZ
shares. BANC untyped is almost all optic lobe (88.9%; OL_ME/OL_LO/OL_LOP),
while MCNS untyped is central brain 57.0%, VNC 23.1%, optic 13.0% and GNG 6.9%.
Top residual ROIs: FAFB AVLP/LO/PVLP/SMP/PLP; MCNS CentralBrain/VLNP/Optic/
VMNP/INP; BANC CB_AVLP/CB_PVLP/CB_SPS/OL_LO/CB_SMP.

## Pending

- Expanded position deck. Male-CNS has EB/FB meshes; PB/NO/GNG/VNC meshes are
  not cached. VNC can use `vnc_mesh=True`; PB/NO/GNG need a mesh fetch before a
  complete CX/SEZ page.

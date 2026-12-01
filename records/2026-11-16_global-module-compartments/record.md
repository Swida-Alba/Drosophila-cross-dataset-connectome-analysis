# Global module compartments — optic, central brain, VNC, GNG/SEZ

Generated 2026-11-16 from DROCAT status `ba000de7` (see `provenance.json`).
This is a coarse **four-way partition of every typed neuron**; it is separate
from the seven-module and expanded eight-module lanes.

Scripts: `analysis/285`–`296` and `301`. Record:
`records/2026-11-16_global-module-compartments/`.

## Rule

Every typed bodyId is assigned to exactly one compartment:

| module | definition |
|---|---|
| **optic** | dominant optic-lobe ROI mass (ME/LO/LOP/AME/LA) |
| **central_brain** | central brain, **including CX, FB/EB, MB, LH, AL and the distributed clock** |
| **VNC** | dominant ventral-nerve-cord mass; MCNS/BANC only |
| **GNG/SEZ** | gnathal ganglion; the SEZ proxy |

FAFB/BANC split each `|`-separated ROI set equally across its distinct tokens.
MCNS uses its disjoint top-level ROIs (`CentralBrain`, `Optic`, `VNC`, `GNG`).
A GNG/SEZ cell is overridden when GNG is at least 50% of its full synapse total;
otherwise the largest compartment wins (ties: GNG/SEZ, VNC, optic, central).
Typed cells with no ROI row fall back to their expanded-lane module. The
partition is exhaustive; **typed `other` is zero**.

## Census

| module | FAFB neurons (share) | MCNS | BANC |
|---|---:|---:|---:|
| optic | 94,807 (68.1%) | 103,554 (62.9%) | 51,824 (43.6%) |
| central_brain | 39,316 (28.2%) | 36,308 (22.1%) | 39,705 (33.4%) |
| VNC | 0 | 21,453 (13.0%) | 23,840 (20.1%) |
| GNG/SEZ | 5,132 (3.7%) | 3,191 (1.94%) | 3,379 (2.85%) |
| **typed total** | **139,255** | **164,506** | **118,748** |

Untyped is reported separately and is not assigned: FAFB 0, MCNS 11,916
(6.75% of the volume), BANC 69,760 (37.0%).

## Connectivity (≥3 synapses, 1-hop)

| module | FAFB intra weight | MCNS | BANC |
|---|---:|---:|---:|
| optic | 29,615,299 | 38,574,183 | 4,390,005 |
| central_brain | 24,233,459 | 31,519,180 | 8,966,461 |
| VNC | — | 18,616,543 | 7,788,458 |
| GNG/SEZ | 2,312,163 | 2,237,586 | 463,464 |

The four 4×4 matrices agree across volumes as follows (nonzero-cell Jaccard /
rank): FAFB–MCNS 0.5625 / 0.537; FAFB–BANC 0.5625 / 0.329; MCNS–BANC
1.000 / 0.941 (MCNS/BANC both have all 16 cells populated; FAFB lacks VNC).

Bilateral edge share at t=3: optic 0.573 / 0.577 / 0.290, central brain
0.479 / 0.477 / 0.288, VNC — / 0.467 / 0.403, GNG/SEZ 0.522 / 0.479 / 0.316
(FAFB / MCNS / BANC).

## Thresholding concept (301)

`figures/fig0_threshold_schematic.{png,svg}` is a **concept-only schematic**,
not a dataset result. Simplified to a single row on one target X: four toy
inputs (A–D = 50, 30, 10, 5 synapses) feed X, whose total input is 500
synapses (the four plus 405 other). Under the absolute rule `t = 10`, A+B+C
survive. Under the relative rule `r = 5 %`, only A+B survive (10 %, 6 %):
with Σ = 500 the ratio cut is 25 synapses, so C (10 synapses, 2 %) passes t
but fails r. The point is that the absolute cut is a fixed count, while the
ratio cut is normalized by the target's total input and therefore
context-dependent. The schematic uses no measured values; do not cite its
counts as data. The folder `manifest.json`'s two fig0 hash entries were
refreshed in place from the regenerated files; `290` was not re-run because
its hardcoded deck field (5 slides / `297`) predates the parallel `302`
nine-page rebuild and would have reset it. The canvas width is 2/3 of the
original (5.74 × 3.2 in; height and font sizes kept) and the SVG is gated
PPT-safe: 36 real Arial `<text>` objects, no pattern / `url(#…)` / raster /
mask / filter fills, self-contained. Both threshold modes share one colour
(blue `#1F6FA8`, tint `#DDEBF7`); the mode is carried by the labels and kept
sets, not by hue. An arrows/width-only bare variant was tried and reverted
the same day; the accepted figure keeps the bead dots, value labels, kept
badges and background boxes.

**Vispath network copy (303).** `figures/threshold_schematic_network/` holds
the same concept drawn through DROCAT's Net-Viz backend
(`vispath_pkg.VisualizePath`, `build_network`/`create_network`) as two
interactive pages, `fig0_threshold_schematic_{t,r}_network.html`, plus a
README — a separate copy; `301`'s matplotlib figure is untouched. Edge
weight = the rule's strength (synapses for t, share for r) and vispath
scales edge width by it; kept = solid blue arrow, dropped = grey dashed
arrow; nodes are neutral tinted round-squares. Gates: 5 nodes / 4 edges per
page, per-edge colour and line_style match the kept set; both pages
verified painted in headless Chrome. Concept-only, not citable.

## Files

- `tables/01_global_module_definitions.csv` — four-module rules.
- `tables/02_global_module_census.csv` — typed neurons and shares.
- `tables/03_global_module_scope.csv` — counts, intra/upstream/downstream weights.
- `tables/04_intra_module_edges_<volume>.csv`,
  `05_upstream_edges_<volume>.csv`,
  `06_downstream_edges_<volume>.csv` — native type pairs and partners.
- `tables/07_global_module_matrix_<volume>.csv` — 4×4 module matrix.
- `tables/08_global_module_top_partners.csv` — top-20 partners.
- `tables/09_global_module_cross_volume.csv`,
  `09_global_module_matrix_similarity.csv` — cross-volume summary.
- `tables/10_global_module_mapper_coverage.csv` — strict-mapper status.
- `tables/11_global_module_untyped.csv` — the only residual population.
- `tables/12_global_module_bilateral_edge_share.csv` — share curves on both axes.
- `tables/13_global_module_per_neuron_io.csv` — directional and merged I/O at
  the ≥3-synapse floor; `total_weight` = upstream + downstream and
  `total_per_neuron` = total / module neuron count.
- `tables/14_brain_only_synapse_sweep.csv`,
  `15_brain_only_ratio_sweep.csv`,
  `16_brain_only_pair_similarity.csv`,
  `17_brain_only_bilateral_share.csv`,
  `18_brain_only_scope.csv` — the all-type brain-only pan-dataset sweep with
  VNC bodyIds removed from MCNS and BANC.
- `figures/fig1_global_module_inventory.{png,svg}` — neurons and native types.
- `figures/fig2_global_module_matrix.{png,svg}` — 4×4 connection-ratio matrices.
- `figures/fig3_global_module_io.{png,svg}` — two linear-y panels: total
  **upstream + downstream** synapses and total synapses per module neuron at
  ≥3 synapses.
- `figures/fig1_user_selection_{optic,central_brain,VNC,GNG-SEZ}.{png,svg}` —
  six-panel comparators; VNC omits FAFB. Synapse axes use ticks
  3/25/50/75/100 and log-y minor ticks.
- `figures/fig1_pan_dataset_comparison.{png,svg}` — copied reference of the
  all-type pan-dataset comparison
  (`data/global_dataset_comparison/figures/fig1_user_selection`); it is not a
  4-module-specific recomputation.
- `figures/fig1_pan_dataset_comparison_brain_only.{png,svg}` — the true
  brain-only counterpart: FAFB is brain, MCNS/BANC use their brain pair tables,
  and all VNC bodyIds are removed. Six panels: edges per type, Jaccard of edges,
  and symmetry score on the synapse and ratio axes.
- `figures/fig3_global_module_io_violin.{png,svg}` — per-neuron distribution
  behind the merged I/O totals, colored by volume, face alpha 0.6. The violin
  y-axis is log10(total + 1), so zero-I/O neurons are included. The long-form
  table field remains `bilateral_edge_share` for cross-lane compatibility; the
  displayed label is **symmetry score**.
- `figures/fig3_global_module_io_median_bar.{png,svg}` — linear-y companion:
  bar = median total I/O per neuron, error bar = Q1–Q3, same module/volume
  grouping.
- `figures/fig1_intra_clock_enriched.{png,svg}` — six-panel enriched
  intra-clock plot: E(t)/32, Jaccard(t), symmetry score(t), E(r)/32,
  Jaccard(r), symmetry score(r). It uses the fig10 t=1–50 / r=0–10 grids and
  no floor marks. Column 1 uses log y with minor ticks. Symmetry scores are
  fractions bounded at 1; the y-axis has 1.05 headroom so top markers are not
  clipped, not because values beyond 1 exist.
- `figures/fig0_threshold_schematic.{png,svg}` — concept-only threshold
  schematic (no data), described above.
- `figures/type_mapper-sub-brain-modules.pptx` — 8-page deck (`302`): cover,
  four ROI-module grid pages (optic, central brain, VNC, GNG/SEZ), two
  three-column dataset grid pages (MCNS/FAFB/BANC, front + bottom per
  volume) at 2/2/3% and again at 10%, summary. Module pages restore the
  `291` ROI meshes (purple #9467bd at 30%) in the MCNS column over the
  native male-CNS brain mesh at 5%, beside FAFB and BANC columns carrying
  the same module ROI meshes in purple at 30% over their native brain
  meshes at 5% (male-cns meshes bridged into FAFB/BANC space by the
  backend; no VNC mesh); the central-brain column uses the derived
  `CBNOGNG` mesh (repaired union of the 79 named CentralBrain child ROIs,
  GNG excluded; stored under
  `data/processed/global_module_compartments/mesh_derivations/`, shas in
  `run_manifest_302.json`); the VNC page omits FAFB (brain-only dataset) and
  shows the BANC native VNC mesh in purple at 30%. Dataset grid pages
  show each volume's full native brain + VNC envelope in its theme hue at
  2% (FAFB, MCNS) / 3% (BANC) — the `04` MESH_ALPHA_ALL convention — and at
  alpha 0.10. Views come from the skeleton backend's per-dataset camera
  family at distance 2.5 (modules front + top, VNC and datasets front +
  bottom). Supersedes `297` and the earlier `302` builds: the 5-page deck
  at `archive/2026-11-16_superseded/225101/figures/`, the 9-page deck and
  225347 scenes at `archive/2026-11-16_superseded/230904/`, the 8-page
  pre-context deck and 230904 scenes at
  `archive/2026-11-17_superseded/002924/`, the brain-only-context deck and
  its shared ctx scenes at `archive/2026-11-17_superseded/005638/`, the
  2%-base ROI deck and the 002924 module / 005638 ctx scenes at
  `archive/2026-11-17_superseded/122901/`, the pre-CBNOGNG ROI deck and
  the 122901 module / ctx scenes at
  `archive/2026-11-17_superseded/150436/`, the difference-mesh ROI deck and
  the 150436 module / ctx scenes at
  `archive/2026-11-17_superseded/160743/`, the decimated-union ROI deck and
  the 160743/162508 module / ctx scenes at
  `archive/2026-11-17_superseded/163018/`, and the interrupted first run's
  partial scenes (stamp 225101) at
  `archive/2026-11-16_superseded/225347/data/processed/global_module_compartments/`.
- `manifest.json` — hashes and gates.

## Caveats

1. **Central brain is a coarse umbrella**, not a replacement for the detailed
   seven/eight-module lanes. It absorbs CX, FB/EB, MB, LH, AL and clock.
2. **Optic is region-based**, so it includes photoreceptors and other neurons
   whose dominant arbor is optic; it is not the intrinsic-only optic module.
3. **VNC has no FAFB row**; VNC comparisons are MCNS–BANC only.
4. BANC’s full indexed pair table drops 4,038,661 edges with an endpoint
   outside the 188,508-neuron index; BANC weights are lower bounds.
5. MCNS `CentralBrain` is a hierarchical parent of `GNG`; the GNG override is
   required and is defined above.
6. Mapper coverage is weak for BANC central/VNC/GNG (767 / 648 / 71 conflict,
   2,388 / 124 / 184 unmapped); do not quote cross-volume Jaccard without
   `10_global_module_mapper_coverage.csv`.
7. The deck is a context view, not a cell overlay: module ROI meshes at 30%
   purple over base brain meshes at 5%; the two dataset grid pages show full
   envelopes at 2% (FAFB, MCNS) / 3% (BANC) and 10%; FAFB is
   brain-only. BANC's front/bottom cameras are its native family (front eye
   -Y, bottom eye -Z); the default-family eye `297` used rendered BANC's
   bottom as "front" and clipped the elongated brain+VNC at distance 1.75.
8. `fig0_threshold_schematic` is a **concept illustration, not a dataset
   result**; its toy counts are invented to make the two rules differ.
9. **Central-brain data vs mesh.** The central-brain *roster* excludes
   GNG/SEZ: all GNG-dominant cells sit in the GNG/SEZ module (FAFB maps
   `GNG`, BANC maps `CB_GNG_*`; MCNS uses the ≥50% override), and the audit
   finds max GNG share 25% among weighted MCNS central cells (59 zero-total
   fallback cells have undefined shares). The NeuPrint `CentralBrain`
   **mesh** contains the GNG (99.6% of GNG surface vertices lie inside it),
   and subtracting it leaves a cavity hidden inside the envelope — so the
   deck instead draws the repaired **union of the 79 named CentralBrain
   child ROIs** (NeuPrint male-cns hierarchy minus GNG;
   `CentralBrain-unspecified` has no mesh and is omitted) in all three
   native spaces (`tables/22_central_brain_rois_no_gng.csv`,
   `mesh_derivations/`; pymeshfix + manifold3d in a throwaway venv, used at
   full union resolution — 1.70–1.78M triangles, 75–78 MB per space;
   decimating to 160k/400k triangles made the smooth outer shell visibly
   faceted; union volumes MCNS 1.88e13 / FLYWIRE 7.96e15 / BANC
   6.96e15 nm³). The GNG region is empty by construction. Re-derive if
   DROCAT's ROI-mesh bridging changes.

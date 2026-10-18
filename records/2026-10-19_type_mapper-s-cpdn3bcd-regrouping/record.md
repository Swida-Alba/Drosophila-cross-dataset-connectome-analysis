# 70 — s-CPDN3B/C/D regrouped into three groups and drawn in the Skeleton backend

**Date**: 2026-10-19 01:49 → 01:51 · **Script**:
`analysis/70_s_cpdn3bcd_regrouping.py` ·
**DROCAT**: `454454e3cafd713729e9a1879da27395acc0c06f` on `v4.5.0`,
**`drocat_dirty: false`** ·
**Grade**: **quotable** (deterministic partitions and rendered scenes).

## Question

The settled s-CPDN3B, s-CPDN3C and s-CPDN3D labels are weakly cohesive.
Regroup their **neurons** into three groups from the connectivity
`rank_corr_union` score and from the morphology `vector_v2` score
separately, then into three groups using both together, and draw the joint
three groups through the UI's Visualization → Skeleton backend.

## Method

Per volume (a skeleton scene binds one dataset):

- align the connectivity `bodyid_similarity_rank_corr_union_overall.csv` and
  the morphology `bodyid_similarity_vector_v2.csv` on their common bodyIds;
- turn each signed score into an affinity `A = (s + 1) / 2`;
- cluster each affinity into **three** groups with spectral clustering
  (precomputed affinity, k-means labeling, seed 0, `n_init=50`);
- build the **joint** affinity `A_joint = (A_conn + A_morph) / 2` and cluster
  it the same way;
- order the groups G1/G2/G3 by size descending (ties by smallest bodyId).

The three partitions are retained per volume. The joint partition is the one
rendered. BANC's connectionless neuron `720575941487532610` has no
connectivity profile and is excluded from **all three** partitions (the common
set), so every partition compares the same neurons; morphology keeps it in its
own run.

The layer map (`layer,neuron,color`) is the skeleton backend's own
`layer_map_csv` contract, rendered with `legend_mode='tree'`,
`skeleton_mode='tube'`, `skip_synapse=True`, the volume's native brain mesh and
no synapses.

## Populations and group sizes

| volume | n | connectivity | morphology | joint |
| --- | ---: | --- | --- | --- |
| male-cns:v1.0 | 98 | 54 / 24 / 20 | 41 / 29 / 28 | **40 / 29 / 29** |
| flywire_FAFB_v783 | 94 | 51 / 25 / 18 | 41 / 32 / 21 | **38 / 35 / 21** |
| banc_v888 | 69 | 27 / 23 / 19 | 29 / 23 / 17 | **29 / 25 / 15** |

Settled composition: MCNS 23 B / 36 C / 39 D; FAFB 25 / 32 / 37; BANC
16 / 18 / 35. The joint groups are:

- **MCNS** G1 40 (B 21, C 0, D 19), G2 29 (B 2, C 14, D 13), G3 29
  (B 0, C 22, D 7);
- **FAFB** G1 38 (B 11, C 9, D 18), G2 35 (B 14, C 4, D 17), G3 21
  (B 0, C 19, D 2);
- **BANC** G1 29 (B 4, C 8, D 17), G2 25 (B 12, C 1, D 12), G3 15
  (B 0, C 9, D 6).

## Findings

- **Connectivity and morphology group the neurons almost independently.**
  ARI(connectivity, morphology) is **0.089 / 0.018 / 0.133** for
  MCNS / FAFB / BANC. Connectivity-only has one B-rich group (MCNS 19 of its 24 members are
  B, FAFB 21 of 25, BANC 10 of 23 — the BANC group is mixed with 12 D),
  while s-CPDN3C and s-CPDN3D mix; morphology-only separates the C-rich
  neurons from the B/D mix.
- **The joint partition follows morphology more than connectivity.** ARI
  (joint, morphology) is **0.503 / 0.753 / 0.587**, against ARI(joint,
  connectivity) **0.285 / 0.040 / 0.267**. The equal-weight affinity is
  honored, but the morphology score has the stronger cluster structure
  (silhouette 0.345 / 0.506 / 0.317 vs 0.157 / 0.153 / 0.089 for
  connectivity), so it carries more of the joint geometry.
- **The three settled labels are not recovered.** ARI(joint, settled labels)
  is **0.243 / 0.147 / 0.098**, and every joint group mixes at least two
  settled labels. The strongest recurring split is a C-rich group (MCNS G3,
  FAFB G3, BANC G3) against a B/D-rich group, not B vs C vs D.
- **Seed stability is exact.** All three partitions have median ARI 1.000
  against seed 0 across seeds 1–20 (`cluster_stability.csv`; min 1.000).
- **Three is the requested cut, not a silhouette optimum.** The joint
  silhouette is highest at k=4 for MCNS (0.216 vs 0.195 at k=3), at k=2 for
  FAFB (0.173 vs 0.165) and at k=2 for BANC (0.164 vs 0.111). Morphology
  peaks at k=2 in all three volumes; connectivity silhouette is highest at
  k=6 in all three volumes. The full k=2…6 sweep is published in `k_selection.csv` so the cut can
  be revisited rather than treated as data-selected.
- **The connectivity partition depends on direction.** ARI(overall,
  upstream/downstream) is 0.489/0.699 (MCNS), 0.536/0.414 (FAFB),
  0.366/0.517 (BANC). The deliverable declares the **overall** rank-union
  matrix as the primary and publishes the sensitivity rather than hiding it.

## Visualizations

`VisualizeSkeleton` produced one interactive scene per volume, each with the
three joint groups as tree-legend roots and the settled types as the middle
row:

| volume | scene | size |
| --- | --- | ---: |
| male-cns:v1.0 | `visualization/male-cns_v1_0/plot-3d_MCNS_groups_MCNS/groups_MCNS.html` | 10.94 MB |
| flywire_FAFB_v783 | `visualization/flywire_FAFB_v783/plot-3d_FAFB_groups_FAFB/groups_FAFB.html` | 10.11 MB |
| banc_v888 | `visualization/banc_v888/plot-3d_BANC_groups_BANCv888/groups_BANCv888.html` | 15.74 MB |

Rendered state verified in Chrome through the localhost report: each scene
mounts one Plotly 3D graph plus a canvas, the tree panel lists exactly
`G1_n…`, `G2_n…`, `G3_n…`, and the console carries only the legend banner and
a Canvas2D readback warning — no errors. The scenes are renders and stay
untracked; the layer maps, tables, figures and report are tracked.

## Deliverables

`data/profiling_and_comparison/standalone_type_comparisons/s-CPDN3B_C_D_regrouping/`

- `tables/cluster_members.csv` — 261 rows (98 + 94 + 69) with the
  connectivity, morphology and joint assignment of every neuron;
- `tables/cluster_summary.csv` — 27 rows (3 volumes × 3 partitions × 3
  groups) with settled composition, within/between means and silhouette;
- `tables/partition_agreement.csv` — 24 ARIs including the direction
  sensitivity;
- `tables/k_selection.csv`, `tables/cluster_stability.csv`;
- `tables/affinity_joint_<volume>.csv` — the joint affinity matrices;
- `layer_maps/layer_map_<volume>.csv` — the skeleton inputs;
- `figures/affinity_<volume>.png`, `figures/partitions_<volume>.png`;
- `report.html` + `README.md` + `open_report_in_chrome.command`.

`records/2026-10-19_type_mapper-s-cpdn3bcd-regrouping/run_manifest.json` pins
the inputs and their hashes, the clustering parameters and library versions,
the populations and group sizes, the agreement/stability/k-sweep tables, the
scene sizes and hashes, and the nine gates.

## Gates — all green (9)

One connectivity and one morphology run folder; three labels in both run
parameters and both morphology methods; square finite symmetric matrices on a
non-empty common bodyId set; exactly three non-empty groups per partition
covering every neuron once; joint partition stable across 20 seeds (median
ARI ≥ 0.99); three unique layer colors and every bodyId once in every layer
map; one skeleton HTML per volume above the 200,000-byte floor;
`viz_layer_info.csv` carries every layer and neuron; report, tables, figures
and layer maps present.

## Decisions

- **Affinity shift, not min-max:** `(s + 1) / 2` preserves the signed-score
  interpretation and puts both modalities on the same [0, 1] scale; the joint
  is an equal-weight average in that space.
- **Spectral clustering** was chosen over average linkage because the
  connectivity affinity has little hierarchical structure and average
  linkage produced a singleton in BANC; spectral gives balanced groups and
  the result is exactly seed-stable.
- **No settled label enters the clustering.** The labels are used only for
  interpretation and ARIs.
- **`rank_corr_union overall` and `vector_v2`** are the declared scores. The
  other connectivity directions and NBLAST are not used; their partitions
  would answer a different question.
- The derived folder keeps one generation; a re-run replaces it in place.
  The earlier skip-render manifest is preserved beside the final one.

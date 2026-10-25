# 2026-10-25 — consensus subgroups within the five s-CPDN3 subtypes

## Question

The five s-CPDN3 subtypes are broad morphological classes. Split each broad subtype into its
native FlyWire cell-type count — A 4, B 5, C 7, D 8, E 2 (26 overall) — using the Jaccard matrix,
and report where the resulting subgroups fall relative to the DN2 floor and the five broad
subtypes. The subgroup number is anchored to the paper's 26 native cell types; the partition
itself is data-driven.

## Inputs

- `data/profiling_and_comparison/figures/bodyid_jaccard_apdn3_cpdn3ae/` — the bodyId Jaccard
  matrices and label order.
- `data/profiling_and_comparison/figures/bodyid_vector_v2_apdn3_cpdn3ae/` — vector_v2 as a
  secondary morphology descriptor.
- `data/profiling_and_comparison/figures/floor_scatter/floor_tests_filled.csv` — per-volume DN2
  floors.
- `datasets/flywire_FAFB_v783/flywire_FAFB_v783_allneurons_neuron_df.parquet` — FAFB
  `additional_type(s)` native cell types.

## Method

Within each broad subtype, neurons are clustered by a **consensus** of four partitions at the
fixed k: spectral (Jaccard affinity), average, complete and Ward linkage on 1 − Jaccard. The four
labelings form a co-association matrix, cut by average linkage; a group under two neurons is
repaired by moving the most similar donor. This is the consensus that was the best
non-degenerate method under the size-weighted Jaccard mean in the 2026-10-23 comparison.
Subgroups are sorted by descending Jaccard mean and labelled A1..Ak, B1..Bk, etc. The run uses the
full per-volume neuron set (no hemisphere-balanced draws) and vector_v2 is not used to cluster.

## Results

Overall, 26 subgroups per volume:

| dataset | n | mean | size-weighted | pair-weighted | min | above floor |
|---|---:|---:|---:|---:|---:|---:|
| MCNS | 159 | .382 | .363 | .334 | .228 | 25/26 (floor .2655) |
| FAFB | 157 | .370 | .350 | .323 | .222 | 21/26 (floor .2586) |
| BANC | 114 | .162 | .168 | .168 | .000 | 17/26 (floor .1356) |

By broad subtype (mean / size-weighted / pair-weighted / min / above floor):

| dataset | A (4) | B (5) | C (7) | D (8) | E (2) |
|---|---|---|---|---|---|
| MCNS | .328/.314/.302/.290 · 4/4 | .394/.396/.399/.374 · 5/5 | .395/.391/.385/.323 · 7/7 | .416/.411/.404/.304 · 8/8 | .284/.284/.284/.228 · 1/2 |
| FAFB | .284/.282/.276/.222 · 1/4 | .317/.317/.318/.253 · 4/5 | .391/.393/.389/.261 · 7/7 | .438/.430/.425/.336 · 8/8 | .327/.312/.296/.251 · 1/2 |
| BANC | .158/.161/.163/.105 · 3/4 | .158/.168/.174/.100 · 3/5 | .142/.151/.170/.000 · 4/7 | .195/.202/.208/.132 · 7/8 | .118/.119/.120/.114 · 0/2 |

**FAFB native comparison.** The paper's 26 native FlyWire cell types give mean **.366**,
size-weighted **.335**, pair-weighted **.303**, min **.232**, 22/26 above the floor. The derived
subgroups are slightly better on both weighted means (.350/.323) but clear one fewer group
(21/26). The derived subgroups are connectivity-driven, not a re-annotation: the per-broad ARI
against the native types is **A .490, B .514, C .632, D .817, E .693**. Many subgroups are pure
one native type (e.g. A1 = CB1791 ×9, B1 = CB1011 ×5, C1 = CB2568 ×3); others merge or split
native types.

**BANC** is the weak volume: 17/26 subgroups clear its lower 0.1356 floor, but the minimum is
0.000 (C8 is a two-neuron zero-similarity pair) and the size-weighted mean is only .168. The
subgroups do not create connectivity coherence that the volume does not contain.

## Outputs

`data/profiling_and_comparison/figures/s_cpdn3_subgroups/`:

- `subgroups_members.csv` — 430 rows, one per neuron; dataset, broad subtype, subgroup, bodyId,
  subgroup Jaccard/vector_v2 means, FAFB native label.
- `subgroups_summary.csv` — 78 rows, one per subgroup; n, Jaccard mean/min/max, vector_v2 mean,
  floor/pass, FAFB native composition/purity.
- `subgroups_by_broad.csv` — 15 rows; k, mean/size-weighted/pair-weighted/min, floor coverage,
  sizes, FAFB native ARI.
- `subgroups_overall.csv` — 3 rows.
- `subgroups_means.png/.svg` — subgroup means by broad subtype with the DN2 floor and the
  broad-subtype mean rule; point area scales with n.
- `README.md`.

## Gates — all green

- All five broad subtypes in every volume; every split has the requested k and every group at
  least two neurons.
- Every neuron is in exactly one subgroup: 430 rows, 430 unique bodyIds across the three
  volumes; 26 subgroups per volume.
- Jaccard and vector_v2 matrices cover the same bodyIds; FAFB native composition is joined for
  all 157 neurons.
- The subgroup-means figure is above 50 KB.

## Caveats

- The subgroups are a connectivity consensus, not a re-annotation of the 26 native FlyWire cell
  types; the ARI shows partial alignment, strongest in D and weakest in A.
- k is anchored to the FAFB native counts. MCNS and BANC use the same k for comparability; they
  do not have the same native cell types.
- This first pass uses all neurons, not the ten hemisphere-balanced draws. A draw-stability run
  is the next step if these subgroups are to be published as a partition.
- BANC's low cohesion and the C8 zero pair are properties of its connectivity, not a failure of
  the consensus.

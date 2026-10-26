# 2026-10-26 — FAFB s-CPDN3C/D morphology reference

## Question

Before changing MCNS SMP227/CB4091 again, learn the FAFB C/D morphology rigorously. Is the paper’s
“dorsal–ventral tail” a reproducible cell-level feature, and can FAFB C/D themselves be
recategorized from morphology?

## Data and method

All 32 FAFB s-CPDN3C neurons (7 fine CB types) and 37 s-CPDN3D neurons (8 fine CB types) from
`flywire_FAFB_v783` were skeletonized from the local release and anchored on the annotated soma
from the neuron table. For each neuron:

- whole front (x–z), side (y–z) and soma-zoom views for one exemplar of every fine type;
- soma-relative z centroid/min/max/range;
- longest terminal branch and its z fraction;
- soma-to-first-branch primary-neurite length and z fraction.

Two independent recategorization tests were run on all 69 neurons:

1. **vector-v2** bodyId morphology matrix, clustered into two groups (spectral, average,
   complete, Ward);
2. **skeleton-shape features** (z centroid/min/max/range, terminal branch, primary neurite,
   tip count), standardized and clustered (GMM, k-means, Ward).

## Findings

C and D are both loop-like central arbors. D is on average **more dorsal** and its longest
terminal branch is **more vertical**:

| feature | C median (IQR) | D median (IQR) |
|---|---:|---:|
| soma-relative z centroid | −28,735 (−41,796 to −21,155) | −19,882 (−33,542 to −6,510) |
| dorsal z extent above soma | 16,534 (7,651 to 19,202) | 29,358 (22,234 to 37,670) |
| z range | 87,078 (72,248 to 100,796) | 93,891 (81,396 to 104,861) |
| longest terminal branch | 31,080 (18,827 to 39,746) | 18,671 (15,149 to 28,723) |
| terminal z fraction | 0.21 (0.13 to 0.39) | 0.27 (0.16 to 0.41) |

The distributions **overlap**; no threshold assigns C vs D at the cell level. C actually has the
longer terminal branches on average.

Recategorization does not recover the paper labels:

| method | ARI | best-mapping accuracy | confusion C/C, C/D, D/C, D/D |
|---|---:|---:|---|
| vector-v2 spectral | .456 | .841 | 1, 31, 27, 10 |
| vector-v2 average | .309 | .783 | 5, 27, 27, 10 |
| vector-v2 complete | .051 | .623 | 32, 0, 26, 11 |
| vector-v2 Ward | .277 | .768 | 7, 25, 28, 9 |
| shape GMM | −.011 | .522 | 10, 22, 11, 26 |
| shape k-means | .003 | .565 | 18, 14, 16, 21 |
| shape Ward | .003 | .565 | 16, 16, 23, 14 |

The PCA scatter shows the paper C/D labels mixed under both representations. A morphology-only
C/D recategorization of FAFB would be invented, not derived.

## Decision for the MCNS grouping

- **SMP227:** the B-vs-D split remains robust—B-like cells show two separated projection areas and
  no loop; D-like cells show a loop. Keep SMP227 B3/D3; do not collapse to D.
- **CB4091:** no morphology-only C/D reassignment is defensible. Keep the original connectivity
  C14/D6 working classification, with the three weak-tail D cells (67273, 78467, 80517) flagged.
- **Final MCNS grouping:** the pre-correction scheme (SMP227 B3/D3, CB4091 C14/D6; .3776, 22/23
  floor) is retained. Both the all-D/all-C group correction and the C16/D4 loop/tail correction
  are withdrawn.

FAFB and BANC grouping are unchanged.

## Outputs

`data/profiling_and_comparison/figures/s_cpdn3_fafb_cd_morphology/`:

- `fafb_cd_metrics.csv` — per-neuron C/D metrics.
- `fafb_C_gallery.png`, `fafb_D_gallery.png` — fine-type exemplars, whole front/side/soma zoom.
- `fafb_cd_feature_summary.png` — C vs D feature distributions.
- `fafb_cd_cluster_comparison.csv` — seven recategorization methods.
- `fafb_cd_recategorization.png` — PCA scatter of vector-v2 and shape clusters.
- `README.md`.

## Gates — all green

- 32 C and 37 D neurons measured; every fine type represented.
- Core morphology metrics finite; optional primary-neurite paths may be missing and are disclosed.
- All three morphology figures exceed 50 KB.
- Seven recategorization methods reported; none recovers C/D.

## Caveats

- The analysis is class-level; the absence of a discrete feature does not mean C and D are
  biologically identical.
- Vector-v2 and skeleton-shape features are not the paper’s full morphological criteria.
- The connectivity C14/D6 split is retained as a working classification, not a morphology claim.
- Dataset-local labels; no cross-dataset homology claim.

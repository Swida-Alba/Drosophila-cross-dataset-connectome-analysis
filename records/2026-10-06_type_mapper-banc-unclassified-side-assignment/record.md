# 2026-10-06 — `37`: sides for BANC's 6 side-unannotated clock neurons, from skeleton density

**Question.** `36` left 6 roster neurons (`CB3252`, `CB3192`, `CB2901`, `CB1770`, `CB1791`,
`CB3508`) out of every symmetry denominator: their `Soma side` is empty because their
`root_position_nm` is None — the index's side derivation has nothing to read. Their skeletons are
cached. Can the skeleton's populated density along the left-right axis assign each a side, with
the rule VALIDATED on the labeled neurons' own density distributions?

**Method.** Per neuron, the share of cached-skeleton nodes (`morphology.find_similar_raw_cache`,
DROCAT's own loader; 207 labeled + 6 unclassified skeletons, 2.4 s) left of a left-right
threshold; the neuron's side = the majority share. The threshold — AND the axis-to-label
orientation — are FIT on the labeled neurons, never assumed.

**The finding the validation exists for.** The raw x axis runs **OPPOSITE** to the index's
`Soma side` labels: labeled-left neurons hold their density at high x. Assuming the direct
orientation scores 24/207; fitting both orientations picks `inverted` at:

- labeled agreement: **207/207 = 1.0000** (threshold 446,270 nm)
- split-half cross-validation: **mean 0.9906, worst 0.9320** over 400 folds
- density separation (label-side share): left-labeled 0.978 ± 0.062, right-labeled 0.160 ± 0.149

**Assignments** (`data/symmetry_per-type/BANC_unclassified_side_assignment.csv`):

| bodyId | type | nodes | label-side density | assigned | confidence |
|---|---|---|---|---|---|
| 720575941432053423 | CB3252 | 124 | 0.097 | **right** | 0.807 |
| 720575941501939851 | CB3192 | 2691 | 0.277 | **right** | 0.446 |
| 720575941551308916 | CB2901 | 133 | 0.000 | **right** | 1.000 |
| 720575941599744192 | CB1770 | 4822 | 1.000 | **left** | 1.000 |
| 720575941613396582 | CB1791 | 3504 | 1.000 | **left** | 1.000 |
| 720575941658994768 | CB3508 | 3195 | 0.497 | **right** | **0.006** |

CB3508's arbor genuinely straddles the threshold — its confidence says the call is a coin flip,
and the file says so rather than hiding it. `36` consumes this file for the empty-sided neurons
only; the labeled neurons' sides stay the volume's own annotation, and the updated BANC symmetry
table carries **0 unclassified** (page 3: 101L/97R; `s-CPDN3E` settles 10L/4R, symmetry 0.4286).

**Not claimed.** A density-based side attribution with a measured error bar (CV ≈ 0.99), not an
annotation edit: nothing here writes to the BANC index, and no claim set moves.

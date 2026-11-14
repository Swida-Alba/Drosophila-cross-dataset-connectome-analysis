# 2026-10-20 — `75`: the soma-side column for BANC's validated 198

**Question.** How do the deck's pages 1–3 separate the unannotated left/right side of BANC's clock
neurons — and can that attribution be published beside `BANC_validated_198.csv` as one new column,
without editing the validated table or the volume index?

**How pages 1–3 handle an unannotated side.** The plates carry one `lr_count:<page>:<basis>:<type>`
caption per cell (63 per page, 189 total, `38`), written `left|right` from `36`'s per-type rows.
There is no `U` bucket. BANC's side is the index's `Soma side`; the six SMP217 neurons whose side is
empty and whose `root_position_nm` is None take `37`'s **validated skeleton-density assignment**
(207/207 agreement on the 207 labeled roster neurons; split-half CV mean 0.9906; the x-axis-to-label
orientation fitted as INVERTED, not assumed). The deck states this in the page-7 note: *"Data: 36/37
(BANC's 6 unclassified neurons sided by validated skeleton density)."* The six assignments are
`CB1770` left, `CB1791` left; `CB3252`, `CB3192`, `CB2901`, `CB3508` right. Page 1 (claims) contains
five of the six; pages 2–3 contain all six.

The deck file labels the **basis pages**, not slide positions. In the current 12-slide
`type_mapper-clock_profile_plate_banc03.pptx` copy, page 1 is slide 1, page 2 is slide 2, and page 3
is slide 4; slides 3 and 5 are the inserted front/top pair pages and repeat page 2's and page 3's
`lr_count` values. BANC's caption sums are **101L|97R = 198** on pages 1 and 3 and
**105L|108R = 213** on page 2 — every unannotated side is already folded into those L/R numbers.

**Script.** `python analysis/75_banc_validated_soma_side.py` (one run; `--dry-run` supported). It
reads the validated table, the `banc_v888` index's `Soma side` column, `37`'s
`BANC_unclassified_side_assignment.csv`, and `36`'s page-3 symmetry rows. It appends `soma_side`
(`left`/`right`) as the twelfth column and writes a NEW file; the source table is not modified.

**Output.** `data/clock_validated_expanded/BANC_validated_198_somaSide.csv` — 198 rows × 12 columns,
sha256 `a15ec89c0d14…`. The original eleven columns are value-for-value identical to
`BANC_validated_198.csv` (sha `b54416237de9…`); `soma_side` is the only addition. 192 values come
from the volume's annotation and 6 from `37`; neither the index nor the claim set moves.

**Verification (all gates green).**

- 198 rows, 198 unique bodyIds, every bodyId present exactly once in the BANC index.
- The index's empty-sided set is exactly `37`'s six-bodyId assignment set; no assignment is applied
  to a labeled neuron.
- Final split **101 left / 97 right**, matching the deck's page-3 caption sum.
- The per-type table equals `BANC_symmetry_per_type.csv` page 3 on all 21 types (e.g. `s-CPDN3A`
  14L/17R, `s-CPDN3E` 10L/4R, `DN2` 2L/1R).
- The output re-reads equal to the assembled table; the original columns compare equal.

**Caveats carried, not hidden.** The six sided neurons are an **inference, not an annotation**:
`CB3508` straddles the density threshold (label-side share 0.497, confidence 0.0059 — effectively a
coin flip), `CB3192` is weak (0.4463), and `CB3252`'s skeleton has only 124 nodes. The six rows are
listed with node counts, densities and confidences in `soma_side_manifest.json`; the labeled 192
stay the volume's own values. `provenance.json` says `drocat_dirty: true` because the session's
DROCAT checkout is dirty; this operation calls no DROCAT module — it reads only the sha-pinned
`banc_v888` index table and the two tracked symmetry files, so the side values do not depend on the
dirty tree.

**Not claimed.** A side annotation for the published validated table, not a claim-set change: no
membership moves, and the numbers are `36`/`37`'s already-published attribution.

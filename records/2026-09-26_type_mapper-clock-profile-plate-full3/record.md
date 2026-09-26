# 2026-09-26 — clock profile plate, revision full3

**What changed from full2:** the three remaining male-CNS double-claims are
assigned to **`s-CPDN3D`**, on the find-homologs evidence you pointed at, so the
male-CNS column is now a true partition. Everything else is the settled spec:
tube mode, 1600×900 viewport at scale 2, `brain_mesh='native'` with
`vnc_mesh=False`, `neuron_alpha=0.5`, minimal per-column crop.

**Scripts:** `03` (assignment + gates) → `04 --stamp full3` → `05 --stamp full3`.

## The assignment and what the evidence does and does not say

`user_data/mcns_double_claimed_assignments.csv` (renamed: it now covers seven
neurons, not the one `5thsLNv_LNd6` quartet) assigns `42274`, `94735`, `124307`
from the `s-CPDN3C`/`s-CPDN3D` double-claim to **`s-CPDN3D`**, on
`data/raw/homologs/homologs_MCNS_to_FAFB_100133_105297_124307_94735_84060_42274_20260926_184810`
(male-CNS → FAFB find-homologs, 6 queries, 600 matches, generated 2026-09-26
19:01:43; 94 MB on disk, its 300 KB results core force-added).

`03` verifies each row against its own evidence kind and refuses the file if any
row is unsupported. For `best_match` rows that means the assigned FAFB type must
be the neuron's **top bodyId-level match**:

| Neuron | Assigned | Top match | Jaccard | Top-10 type counts |
| --- | --- | --- | --- | --- |
| 42274 | s-CPDN3D | s-CPDN3D | 0.2708 | s-CPDN3C 4, **s-CPDN3D 3**, s-CPDN3B 2, DN1pA 1 |
| 94735 | s-CPDN3D | s-CPDN3D | 0.2826 | **s-CPDN3D 4**, s-CPDN3C 4, s-CPDN3B 2 |
| 124307 | s-CPDN3D | s-CPDN3D | 0.3571 | **s-CPDN3D 4**, s-CPDN3C 4, s-CPDN3B 2 |

**Honest limit on this evidence.** The assignment is supported by the single best
match, but the top-10 neighbourhoods do not clearly favour `s-CPDN3D`: for 42274
`s-CPDN3C` actually outnumbers it 4 to 3, and for the other two the two types tie
at 4 each. So the defensible claim is "the closest FAFB homologue of each of these
three neurons is an `s-CPDN3D` cell", not "`s-CPDN3D` is the better-supported
type". A caption should not overstate it.

The other three queries in that run corroborate the rest of the mapping rather
than changing it: `100133` and `84060` best-match `s-CPDN3B`, which is exactly the
type that claims them, and `105297` best-matches `s-CPDN3B` but is claimed by
nobody — an unmatched neuron worth a look, not a conflict.

One methodological note recorded so it is not repeated: the pooled
`type_level_results.csv` in that run is the wrong file for this question. It ranks
type-pooled adjacency, its `source_type` is `SMP227` for all six queries, and its
top rows are small-member types like `l_NSC_DH31`, so it neither supports nor
contradicts a per-neuron assignment. `03` reads `bodyid_results.csv` instead.

## Result: the column is now a partition

| Pair | Rows | Sum of per-group | Claim-set union | Disjoint |
| --- | --- | --- | --- | --- |
| FAFB→MCNS | 21 | **204** | **204** | **yes** (was 207 vs 204) |
| FAFB→BANC | 21 | 198 | 198 | yes |

`s-CPDN3C` drops from 19 to 16 male-CNS neurons; `s-CPDN3D` stays at 25.

## Measured run (04, stamp full3)

| Column | Layers | Neurons | `plot_neurons` | export | cells |
| --- | --- | --- | --- | --- | --- |
| FAFB | 21 | 242 | 125.4 s | 42.6 s | 21/21 |
| MCNS | 21 | **204** | 42.1 s | 41.3 s | 21/21 |
| BANC | 21 | 198 | 188.4 s | 39.4 s | 21/21 |

627 neurons, 63 profiles, **479 s**. Clip gate clean on all 63; deck is 3 slides
× 8 rows at 49.3 × 28.7 mm on A4 portrait, geometry gate 0 overflow. Cropped cells
in `data/processed/plate_cells_full3/`, raw renders in
`data/raw/skeleton_profiles/full3/`, both ignored.

## A gate that did not fire, and why

05 supersedes the previous deliverables into `archive/` before writing. This run
it moved the deck but **not the three previews**: they are named
`clock_profile_plate_<n>.png` and my glob looked for `_s<n>`, so they were
overwritten in place. The pattern is fixed and verified against a probe file; the
full2 previews survive in git history (`9772c20`), so nothing was lost — but the
rule was violated by my glob, not by the policy.

## Superseded

`2026-09-26_clock-profile-plate-full2/` moved to
`archive/2026-09-26_pre-full3/records/` per §3, along with 04's full3 run manifest
(process record). `figures/` holds only this revision's deck and previews.

## Single-page compaction (same renders, one page)

Re-composed with `05 --single-page`: all 21 rows on one A4 portrait slide. Height
binds, so the cell width is solved from the page — **21.98 mm cells, 12.81 mm
rows, 0.25 mm pitch** (about 1 px between consecutive male-CNS images, the floor
asked for), with FAFB (10.94 mm) and BANC (6.97 mm) centred inside the same row so
each column keeps its own aspect. Measured from the saved deck: 1 slide, 63
pictures, 21 rows, grid spanning 88.8-155.2 mm with the label column centred, last
row ending at 287 mm of 297.

Two defects this surfaced, both fixed and verified. `fit()` returned `int()` of a
millimetre value, cutting every cell by up to 1 mm (male-CNS 12.00 instead of
12.81 mm) and inflating the pitch to 1.06 mm; and `archive_superseded()` used a
date-only path, so a second re-run overwrote the deck the first had archived -
those intermediate decks survive only in git history (`469c8e8` and later), which
is why the rule matters. Supersede paths now carry a time component.

## Row order

Re-composed (renders untouched) with `user_data/clock_plate_row_order.csv`:
l-LNv, s-LNv, 5th-LNv, LNd_CRY+_ITP+, LNd_CRY+, LNd_CRY-, LPN, DN1a, DN1pA,
DN1pB, DN1pC, DN1pD, DN1pE, DN2, APDN3, l-CPDN3, s-CPDN3A, s-CPDN3B, s-CPDN3C,
s-CPDN3D, s-CPDN3E — read back from the saved deck and matched against the file,
21/21 in order. Colours are keyed to the type rather than the row, so each type
keeps the colour every other artifact uses. The preview PNG draws the title line
only; the provenance note is in the deck's header text box, verified.

## Caveats

`provenance.json` reads `drocat_sha: 54e7ad9` with **`drocat_dirty: true`** (the
head moved twice during this session as other work landed), so this remains a
working figure until DROCAT commits and `03→04→05` re-run (~9 min).

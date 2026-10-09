# 2026-10-09 — `52`: the crop schemes, drawn on the 53 neurons they are assigned to

**Script:** `analysis/52_crop_gallery.py` (`python analysis/52_crop_gallery.py`).
**Datasets:** `flywire_FAFB_v783`, `male-cns:v1.0`, `banc_v888` — read through the published tables.
**DROCAT:** `2fa5f7d`, **`drocat_dirty: true`** (a sibling session has the toolkit's `src/` and `ui/`
modified). **Nothing was rendered**: every pixel is an existing PNG, and no DROCAT call is made.

## Question

The user named 53 neurons in four groups and asked for each one visualized under the scheme that
applies to it — its `block-wide` or `block-dorsal` frame, plus `mesh` and `skeleton` — following
`crop_guide.md`. Four decisions were taken before writing (the user, same day): the DN3 fragments take
`block-dorsal` although they settle blank; the page carries **four** columns, because `mesh` on these
files is nearly the file itself; the deck ships in `figures/` as a deliverable, not as a test
artifact; and `50` is widened rather than re-derived by the consumer.

## What the deck is

`figures/type_mapper-crop_scheme_gallery.pptx` — **A4 landscape, 11 pages, 53 rows, 212 crops**
(sha256 `ff944ad7d416`), previews in `figures/type_mapper-crop_scheme_gallery/{1..11}.png`, crops and
the per-row table in the ignored `data/processed/type_mapper-crop-gallery-20261009_211311/`.

| group | rows | block |
| --- | --- | --- |
| MCNS · SMP227 settled `s-CPDN3B` | 3 | dorsal |
| MCNS · SMP227 settled `s-CPDN3D` | 3 | dorsal |
| MCNS · `5thsLNv_LNd6` double claim | 4 | wide |
| MCNS · CB4091 → `s-CPDN3C` | 14 (7 + 7) | dorsal |
| MCNS · CB4091 → `s-CPDN3D` | 6 | dorsal |
| MCNS · SMP217 → `s-CPDN3A` | 6 | wide |
| BANC · retyped by eye | 6 | dorsal ×5, wide ×1 — per row, and the row label names it |
| BANC · DN3 fragments | 10 (5 + 5) | **borrowed** dorsal |
| BANC · SMP540, the verified addition | 1 | dorsal |

The 53 ids are **derived from the tables, not typed**: `MCNS_validated_245.csv` by `type` and
`mapper_status`, `BANC_validated_198.csv` by `match_annotation == retyped_clock` and the one
`verified_added` row, and `46`'s filed list for the ten `DN3 fragments`. The gate runs both ways — an
asked id missing from its table refuses, and so would a selected row with no image on disk. Census:
**42 rows dorsal, 11 wide**, and the ten borrowed rows are listed by bodyId in the manifest.

## What the gates measured

* **Containment, on both masks.** Every row's own ink box lies inside its projected `block` crop and
  its `population` crop — checked on the `dev > 90` core AND on the mesh-subtracted arbor
  (`50.arbor_measure`), after clamping. 53/53, and the borrowed fragments pass too, which is what
  made the user's assignment safe to draw.
* **The midline under the frame.** Worst drift **1 px** against `50`'s 6 px noise floor, re-fitted
  per portrait here rather than inherited from the measurement.
* **Clamps published, never absorbed: 46 of 212 crops clamp on at least one edge** — 36 in the
  `population` column, 10 in `block`, and every one of them is the **top** margin by 4 px on a
  male-CNS portrait (the frames reach above the mesh box the portrait holds). No crop loses ink,
  because the arbors do not reach that high; the manifest carries the per-edge numbers.
* **Header legibility gated before drawing** (`22.header_fits`), and the saved deck re-opened with
  `05.check_geometry`: 0 shapes off-page.

## Four defects, all found by running or looking, none by arithmetic

1. **A PIL handle outliving its `with`.** The preview paste used the image after the context closed —
   `AttributeError: 'NoneType' object has no attribute 'seek'`. Only the real compose path touches
   it, so a `--dry-run`-clean script still had it (§7's "a refactor whose untouched path was never
   run", arrived at from the other side).
2. **The note drew THROUGH the column headers.** Both sat inside the head band, and the rendered page
   showed `[crop_guide.md §4). [borrowed] = …` overprinted on `mesh (today) / population / …`.
   `header_fits` cannot see it, because it measures the note against its own box, not against what
   else lives in the band. Fixed by stacking three zones — note box, header row, then rows — and the
   band grew to 21.5 mm. This is the §7 trap ("a python-pptx text box does not clip") in a new
   guise: a gate that checks a box in isolation certifies nothing about its neighbours.
3. **A4 portrait was the wrong page for four columns.** 38.8 mm per crop, 29×17 mm on a 14-row page —
   a dorsal arbor in a full-brain frame stops being readable, and legibility is the deck's whole
   purpose. Landscape gives 61.6 mm per column. The choice is recorded in the constant's comment
   rather than left as a silent redesign.
4. **Greedy pagination made an 8 + 2 split** of the ten fragments. A two-row tail page reads as a
   defect, and row height is set by the page's own count, so an even split also makes the two halves
   of a group comparable: 14 → 7 + 7, 10 → 5 + 5.

One more, caught between the two scripts: `50.block_of` returns **scheme** names (`block-dorsal`) while
the measurement JSON keys its blocks by **short** names (`dorsal`), and the first run died on
`KeyError: 'block-dorsal'`. Two vocabularies for one concept is the drift the naming pass exists to
prevent; the lookup is now keyed through `50.BLOCK_SCHEMES` in one place.

## What the arbor ratio says at 53 rows

`50`'s portrait-only measurement gave 1.09–3.47× (median 1.57 BANC, 2.25 male-CNS). Across the 53
gallery rows the same ratio runs **0.49 to 3.28 (median 1.66)** — and the low end is the instrument,
not the neuron: where a process runs along the mesh's dense structure, the consensus subtraction
removes it too, so the mesh-subtracted arbor is a **floor** on the arbor, never a ceiling. That is
why the containment gate is run on BOTH masks: the core is the part the frames were fitted to, the
arbor is the honest extent, and neither alone bounds the other.

## Grade

`drocat_dirty: true` on this run — the toolkit has a sibling session's work in it. The script makes no
DROCAT call (it reads PNGs and imports `05`/`08`/`50`/`22` from this repo), so the dirt is about the
provenance record rather than about doubt; the numbers will be identical on a clean tree, and re-running
is one command.

## Next

`crop_guide.md` §1/§6 gain the core-vs-arbor wording with these numbers, §9 is corrected to the
measured 36 + 23 portrait inventory, and a new §10 records the gallery recipe (four columns, the
clamped top margin, the borrowed-frame rule). If the user then assigns a scheme to a real page —
`population` or `block-*` on the plate — that is a compose-time change in `05`, which this pass did
not touch.

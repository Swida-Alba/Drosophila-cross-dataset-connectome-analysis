# 2026-10-09 — `52`: the crop schemes, drawn on the 53 neurons they are assigned to

**Script:** `analysis/52_crop_scheme_gallery.py` (`python analysis/52_crop_scheme_gallery.py`).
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
(sha256 `b1eab65a15c1`, 23,091,126 B), previews in
`figures/type_mapper-crop_scheme_gallery/{1..11}.png`, crops and the per-row table in the ignored
`data/processed/type_mapper-crop-scheme-gallery-20261009_213129/`.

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
* **Looked at, not just gated.** The final deck was converted through LibreOffice to an 11-page A4
  landscape PDF and four pages read (1, 4, 9, 11): the note sits above the column headers rather than
  across them, the `mesh` and `population` columns are visibly the same framing on these already-cropped
  portraits while `skeleton` is tight and `block` reaches wider, the 14-row group divides 7 + 7 with
  `part 1/2` in the title, the five borrowed fragments carry `[borrowed]` in their row label, and
  `SMP540` holds its own last page as a single row.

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

## The rename, and what a re-save does to a deck container

The script was first committed as `analysis/52_crop_gallery.py` while its deck, its record folder and
its whole row vocabulary were `crop_scheme_gallery` — one figure, two names, and the shorter one was
the file a reader would `git grep`. `git mv -f` made the file match the deliverable, and its working
directory moved with it, so the next run wrote a new stamp (`20261009_213129`) and superseded its own
previous generation into `archive/2026-10-09_superseded/213204/` (12 files: the deck plus its eleven
previews, each re-hashed byte-identical to `git show HEAD:`).

**A re-save moves the container and moves no pixels.** The deck's sha went `ff944ad7d416 → b1eab65a15c1`
while all **eleven preview PNGs are byte-identical to the previous generation** (measured per file, not
asserted) and the deck's 212 embedded pictures are page-for-page identical. python-pptx re-zips the
package on every save, so a `.pptx` digest is not a claim about content: the content claims here are the
per-page picture digests and the previews, and both were measured. That is also why the superseded
generation was **restored** rather than the manifest edited — see below.

The date-keyed record folder therefore held one manifest for two passes, and §7's rule was applied: the
first pass's manifest is preserved beside it as `run_manifest-20261009_211311-first-pass.json`
(`ca0fe432d9c4`, re-hashed against `git show HEAD:` byte-for-byte), so the renamed deck's record
still documents the generation it replaced.

**A fifth defect, found by the docs sweep rather than by the deck.** Mid-session the archive folder above
was deleted as redundant — git already held those exact bytes — and the live `run_manifest.json` kept
listing its 12 paths. A manifest citing files that do not exist is the §7 "a path the run itself retires"
trap in a new form: nothing executes those strings, so no gate can see them rot, and the next reader who
follows one finds a gap where a deliverable's history should be. The fix was to restore the folder from
`git show HEAD:` (12 files, each verified byte-identical) rather than to hand-edit the manifest — §3
says a superseded generation is never deleted, and a script's own output is not something a docs pass
should rewrite. The general rule: deleting an archived generation is only allowed when **nothing cites
it**; check the citations first, because the run that wrote them did not know they would be orphaned.

## Grade

`drocat_dirty: true` on this run — the toolkit has a sibling session's work in it. The script makes no
DROCAT call (it reads PNGs and imports `05`/`08`/`50`/`22` from this repo), so the dirt is about the
provenance record rather than about doubt; the numbers will be identical on a clean tree, and re-running
is one command.

## Docs this run updated, and what is still open

`crop_guide.md` §1 and §6 carry the core-vs-arbor wording with these numbers, §9 is corrected to the
measured 36 + 23 portrait inventory, and §10 records the gallery recipe (four columns, the clamped top
margin, the borrowed-frame rule) — that section is what this script proves out. `AGENTS.md` gained rows
51 and 52, `ARTIFACT_INDEX.md` §2.34 and §2.35, `records/README.md` two rows, and row 50 carries the
fifth pass. Still open for the user: assigning a scheme to a real page. `50.CROP_SCHEMES[*].usage`
reads `proposed` on every selectable row and nothing in the pipeline reads it, so putting `population`
or `block-*` on the plate is a compose-time change in `05`, which this pass did not touch.

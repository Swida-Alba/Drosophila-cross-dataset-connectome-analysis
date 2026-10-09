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

> **Superseded by this record's second pass below.** This section describes the first deliverable as
> it stood at stamp `20261009_213129`; the user then restated the unit of the figure, and these pages
> moved into `figures/type_mapper-validation-expansion.pptx` in A4 portrait. The landscape deck named
> here is at `archive/2026-10-09_superseded/223100/figures/`, byte-identical to the git commit that
> holds it, and the paths below resolve there rather than in `figures/`.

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

## Second pass (same day) — the groups aggregated, and the pages moved into the validation deck

The user read the landscape gallery and corrected the unit of the figure: *"when I assign these
groups before the plan, I mean an aggregated visualization per-group … but you have exported the
per-neuron profiles, please add a grouped visualization for the groups having more than 1 neurons.
one more thing, the pptx should be in A4 layout like `figures/type_mapper-validation-expansion.pptx`
and you should write these visualizations to this validation pptx file directly."* Three questions
were asked and answered before writing: both page kinds go into that deck in A4 (the landscape file
is retired), the double claim is grouped **exactly as the user listed it** ({13531, 14633}, then
11901 and 12254 alone), and each aggregate page carries **all four** framings.

**What the deck is now.** `figures/type_mapper-validation-expansion.pptx`, A4 portrait, **10 pages →
24**: pages 11-18 are the 8 group aggregates (one per group of more than one neuron), pages 19-24 the
53 per-neuron rows in 6 pages, **244 new embedded pictures** (`93c71a1b8e03`, 40,317,312 B). The
append was verified additive from git rather than from the script's own word: pages 1-10's ordered
embedded-picture digest lists are identical before and after (84 pictures), their eleven previews are
byte-identical, and the appended pages carry exactly the pictures this run wrote. `figures/
type_mapper-crop_scheme_gallery.pptx` and its 11 previews moved as one group to
`archive/2026-10-09_superseded/223100/figures/` by `git mv`, each re-hashed byte-identical to
`git show HEAD:`; the pre-append bytes of the validation deck are at `…/222926/`, which is the path
the run manifest cites.

**The aggregate is composited, not rendered.** Per-pixel MAX DEVIATION FROM BACKGROUND over the
members' existing portraits — `50`'s own §1 quantity, so no new instrument enters the figure. Its
precondition was measured before anything was drawn: **male-CNS's 36 portraits are all 1332×790 with
mesh box (28,29,1304,761) and BANC's 17 are all 1899×627 with (26,29,1871,598)**, so aligning members
on that box is exact; a group whose portraits disagree refuses the run. What the merge cannot separate
is published per group rather than absorbed: `overlap_px` runs from **38 px** (SMP227's three
`s-CPDN3D`) to **4,387 of 17,343** (CB4091's fourteen `s-CPDN3C`), because two neurons crossing at one
pixel paint one — the number a reader needs before treating a panel as a count. Every member's core
AND arbor box still sits inside the group's `population` and `block` crops (8/8), the composite's own
mesh box equals the shared box, and its projected midline matches its own mirror fit to ≤1 px.

**The groups are the user's, and one of them is not in a column.** Fifteen, derived from the tables —
except the double claim: {13531, 14633} + 11901 + 12254 is not what `settled_type` gives (that pairs
13531+12254), it is what `instance` gives (the pair is the `_L` neuron set). So the split is DECLARED
and gated both ways: it must partition the table's rows for that type, and the two-neuron group must
be the `_L` instance. A declaration a roster change can break loudly is a rule; one that cannot is a
transcription.

**Three defects, all from executing the path a `--dry-run` never touches** (AGENTS §7's
"prove the plan, not the run", arriving a seventh time):

1. the aggregate was measured by a **second, narrower instrument** than a row — it called `frames_of`
   where the row path calls `measure_one`, and died on `KeyError: 'aspects'`, then `'core_px'`. The
   fix is not to fill the second dict but to delete the shortcut: both paths now call `measure_one`,
   and the aspect map moved into `frames_of`, where the boxes are made.
2. a **scratch `--out-deck` outside the project crashed on `relative_to(be.PROJECT)`** in two places.
   `45` records this exact defect; the answer is one `rel()` helper, and the reason it keeps recurring
   is that the scratch path is the one nobody exercises until they are brave.
3. **the probe run overwrote the deliverable's `run_manifest.json`**, because `be.new_record` keys on
   the date+topic and a date-keyed folder holds ONE manifest (§7, now the eighth time in two days).
   The manifest was restored from git — the prior landscape pass is preserved as
   `run_manifest-20261009_213129-landscape-gallery.json` (`853fd6925d35`, re-hashed byte-identical) —
   and a `--out-deck` or `--no-page` run now writes its own `…-probe-run` topic, which is what the
   second probe of this pass did.

**Two layout numbers that are measurements, not preferences.** Row height went 20 mm → 18 mm because
at 20 mm the packer stranded a **2-row page** (10/7/7/6/10/**2**/11): the ten fragments cannot share a
page with the two singletons before them, and "never split a group" plus "keep the user's order" makes
that arithmetic unavoidable. At 18 mm the same rules give 10/7/7/12/6/11 with no sparse page, and the
crop is still 39.6 mm wide — which is what legibility is a function of, not the row pitch. And
`22.header_fits` refused a title of 85 characters against the ~82 a 12 pt line holds at 186 mm, so the
TITLE lost its tail (`… : 10 neurons`) rather than the head band growing past what the page can spare.
The page size itself is read back out of the target deck with `Presentation().slide_width`, so a
portrait deck cannot be handed a landscape layout by habit.

**One helper moved between scripts.** `page_pictures()` and `first_lines()` — the page-identity check
`45` invented for its own append — now live in `05`, and `45` calls them there. Two definitions of one
contract across two scripts that append to one deck is exactly the shape §7 records as
"two scripts joined by prose"; both were run over the live deck before and after the move and return
byte-identical results (10 pages, 84 pictures).

**Looked at.** The final deck through LibreOffice to a 24-page PDF: page 14 (CB4091's fourteen
`s-CPDN3C`) shows the band of arbors the four framings cut differently — `mesh` whole-brain,
`population` clamped 4 px at the top, `skeleton` tight on the group, `block-dorsal` the assigned frame;
page 18 shows the ten borrowed fragments as small red bits inside a frame built for whole neurons, which
is what `[borrowed]` is for; page 19 reads five bands and ten rows with every label legible at 18 mm.

**Grade:** DROCAT `e4f3034`, **`drocat_dirty: true`** (a sibling session; the toolkit moved twice
during this pass, `2fa5f7d → e642ce3 → e4f3034`). The script makes no DROCAT call — it reads PNGs and
imports `05`/`08`/`22`/`50` from this repo — so the grade is about provenance, not doubt; the numbers
will be identical on a clean tree and re-running is one command.

## Third pass (same day) — the user looked, and two things were wrong

**Pages 11 and 12 held the same image.** The composites were named `<vol>__<n members>__<block>`, and
male-CNS's two three-neuron groups — `SMP227 → s-CPDN3B` and `SMP227 → s-CPDN3D` — are both
`MCNS__3__block-dorsal`, so the second composite overwrote the first on disk before any page was
drawn, and both pages embedded the same bytes. Every gate passed: the overlap numbers differed per
group (117 px vs 38 px), because the gate read the members in memory, while the page read the file.
That is the shape of the bug — a name two things can share is not an identity, and the collision is
invisible to any check that does not look at the bytes a page actually carries. The user found it by
looking at the deck. `group_slug()` now names each composite by its group key, and the run gates the
thing the first pass could not see: **for every one of the four columns, no two groups' crops may be
byte-identical unless their member sets are identical** — a check that fires on the collision and
stays silent for a singleton, whose composite legitimately is its own portrait.

**The eight aggregate pages were not what "per-group" meant.** The user asked for the 15 groups on
**two pages** — one for male-CNS, one for BANC — one row per group, four columns for the four
framings, and the existing group pages removed. So a group is now a ROW and a framing is a COLUMN:
what varies down a column is the frame, compared across groups at one glance, and a single-neuron
group composites to its own portrait, which is what lets 8 + 7 groups sit on two pages with one row
shape. The deck is **18 pages / 356 pictures**: 10 (`22` + `45`) + 2 group pages + 6 per-neuron row
pages, with 272 pictures on the pages this run owns.

**Replacing rather than stacking, and the trap in it.** A re-run must not leave a second copy of its
own pages, so `52` now appends the new pages and drops the old ones afterward — drop-first hands
python-pptx a partname a live slide still owns (AGENTS §7, measured on `08`). The first time that ran,
it deleted the NEW row pages and kept the OLD ones: `05.drop_pages` resolved titles through a dict,
and a rebuilt row page repeats its own title (`per-neuron rows, page 1/6: 10 neurons in 5 bands` is
byte-identical text when the packing is unchanged), so the map held the LAST element for that title —
the new one. The helper now takes the FIRST slide in document order, which is the old one by
construction, and reports an ambiguous title rather than resolving it silently. The check that caught
it was the one that says *the deck's last pages must be the pages this run built* — a claim about
identity, not about count: the page count was right (18) while the wrong 6 pages were in it.

**Previews are named by position, so a shrinking deck has to fix them.** The deck went 24 → 18 pages,
so previews 11-18 were rewritten at their FINAL positions (the builders hand back their canvases
instead of writing files as they go) and 19-24 were pruned; otherwise page 19's caption would still be
pointing at a picture that is now page 13's. `28` records the same hazard for a reorder.

**One helper moved again.** `drop_pages` now lives in `05` beside `page_pictures`/`first_lines`, and
`28` delegates to it: three scripts append to or drop from shared decks, and the drop has one
non-obvious rule (first match, never last) that belongs in one file. Proved before delegating:
`08.page_title` and `05.first_lines` agree on every page of both live decks, and `28 --dry-run` still
passes its gates.

**Two more refusals from `22.header_fits`, both answered by shortening text rather than growing the
band**: an 85-character title, then a 4-line note, against the 18 mm head band at 186 mm width.

Re-verified after the replace, from git and not from the script: the ten `22`/`45` pages' ordered
embedded-picture digest lists are identical to HEAD's (84 pictures), their previews byte-identical, no
title appears twice in the deck, `05.check_geometry` is clean, and the two group pages were read
through a LibreOffice PDF conversion — male-CNS's page shows the two SMP227 rows with DIFFERENT
arbors, which is the defect this pass exists to fix.

**Grade unchanged**: DROCAT `e4f3034`, `drocat_dirty: true`; no DROCAT call, nothing re-rendered.

> **Superseded by `records/2026-10-10_type_mapper-crop-scheme-gallery/`.** The max-deviation merge described above is gone: the user then asked for the plate's 21-type palette and neuron alpha 0.8, both of which are render-time properties, so the aggregates are rendered scenes now and `overlap_px` no longer exists in the figure.

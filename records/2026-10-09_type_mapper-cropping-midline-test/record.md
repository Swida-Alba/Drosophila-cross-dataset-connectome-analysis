# 2026-10-09 — `50` mission 1: where each brain's midline actually is, and what the crop is doing

**Question.** The user inspected `figures/type_mapper-clock_profile_plate.pptx` and
`figures/type_mapper-validation-expansion.pptx` and reported that **every skeleton is framed by the
rectangle of the brain-mesh outline** rather than by its own extent, and set three missions:
① identify the brain midline for FAFB / male-CNS / BANC — *not* the image middle — and save a marked
test image per dataset for inspection; ② after that is confirmed, write a crop scheme of the top 2/3
of the height and midline ± 1/3 of the width, symmetric about the midline; ③ crop to fit the
skeleton, minimal rectangle + 2 % padding per margin. Deliverables go to `data/raw/cropping_test/`,
one PNG per source image rather than per deck page, held by `cropping_test.pptx`, for each dataset in
both a type-group and a single-skeleton form.

**This run is mission ① only.** ② and ③ wait on the user's confirmation of the lines, as instructed.

## The premise measured before anything was fixed

`05.content_bbox()` — the function that crops every plate cell — was run against all 63 renders
(21 per volume), and its box equals the box of ink **more than 12 levels off white to within 0 px on
every edge of every cell**. That ink is the mesh: the template is drawn at alpha 0.02, but its
triangles overlap, and where they do the accumulated ink clears the 12-level threshold. So the crop is
the brain outline, not the neuron:

| volume | cells | crop area ÷ skeleton's own box | reference cell (`5th-LNv`), crop vs skeleton |
| --- | --- | --- | --- |
| FAFB | 21 | 1.3× … 10.2×, median 3× | `[935, 562, 2117, 1209]` vs `[1152, 606, 2061, 1068]` |
| male-CNS | 21 | 1.3× … 13.6×, median 3× | `[971, 522, 2236, 1251]` vs `[1172, 571, 2007, 1066]` |
| BANC | 21 | 1.8× … 20.2×, median 5× | `[721, 616, 2538, 1181]` vs `[1047, 665, 2017, 1039]` |

Median across all 63 cells: **73 % of a cell's area carries no neuron ink**. BANC is the worst because
its template is a wide dorsal view. Nothing here says a neuron is *clipped* — measured, every
skeleton's box sits inside its template's box, so the current fault is framing, not truncation. That
matters for ②/③: a crop scheme can be evaluated on the existing renders because nothing has been lost
yet.

## The midline, fitted rather than assumed

Three independent estimates per volume, plus the two answers that are wrong by construction:

| volume | **midline (mirror fit)** | as a fraction of the template's own width | foramen (anatomical landmark) | ink centroid | template bbox centre | image centre | midline − bbox centre |
| --- | --- | --- | --- | --- | --- | --- | --- |
| FAFB | **x = 1614** | 0.5067 | 1622 (−8) | 1613 (−1) | 1605 | 1600 | **+9 px** |
| male-CNS | **x = 1605** | 0.5024 | 1608 (−3) | 1604 (+1) | 1602 | 1600 | **+3 px** |
| BANC | **x = 1530** | **0.4450** | **1531 (−1)** | 1572 (−42) | 1632 | 1600 | **−102 px** |

*FAFB template spans x 930..2280, male-CNS 964..2240, BANC 709..2554; all renders are 3200×1800.*

The instrument is the axis that best maps the template silhouette onto its own mirror image — that is
what "the brain's middle line" means in a front view. **BANC is the case that justifies fitting
instead of assuming**: its template is a dorsal view whose right optic lobe reaches ~63 px further
than its left, so the silhouette's bounding-box centre sits 102 px to the right of the brain's actual
midline and the image centre 70 px right of it. A box built on either of those would be asymmetric
about the brain by ~5 % of the brain's own width — which is exactly the error mission ② is trying not
to make. The independent check is the **foramen**: the centre of the largest white hole the silhouette
encloses lands at x = 1531, one pixel from the fitted axis, and it is a landmark rather than a shape
statistic.

**Why the estimate is fitted on a consensus mask, and what was tried first.** A single cell's fit
wanders: 4 px across FAFB's 21 cells, 4 px across male-CNS's, 2 px across BANC's. The obvious
explanation — the neuron's faint skirt leaking into the "template" band — was tested and **rejected**:
dilating the skeleton mask out by 2, 4 and 6 px left the spread at 3–5 px in every volume. What does
work is pooling: the exporter's camera is content-independent, so the template lands in the same
pixels in every cell while each cell's neurons differ, and the ink present in ≥90 % of a volume's
cells is the mesh with the skirts averaged away. Fitted on that, the axis is stable to ±1 px
(the IoU plateau is 1 px wide) and identical at consensus share 0.90 / 0.95 / 1.00 for FAFB, within
2 px for male-CNS. The per-cell fits are kept as the cross-check and gated: the consensus axis must
lie inside the per-cell range, and no kind may disagree about where the midline falls by more than
0.005 of the template's width.

**The fraction is the portable quantity, and it was tested rather than asserted.** The
single-neuron portraits are cropped frames of a different width (male-CNS 1332×790, BANC 1899×627), so
a pixel axis means nothing across kinds. Projecting the adopted fraction onto each portrait's own
template box lands within **1 px** of that image's own mirror fit in both volumes where a portrait
exists — which is what lets one number per dataset drive missions ② and ③.

## What the marked images show

`data/raw/cropping_test/` holds `midline_<VOLUME>_group-5th-LNv.png` for all three volumes and
`midline_<VOLUME>_single-<id>.png` for male-CNS and BANC, assembled by `cropping_test.pptx` (5 image
slides + a legend slide). On each: **red solid** = the adopted midline, **orange dashed** = that
fraction projected from the consensus (portraits only), **cyan dashed** = the foramen, **green
dotted** = the ink centroid, **blue dotted** = the template bbox centre, **grey dashed** = the image
centre, **grey box** = the template's extent, **magenta box** = the skeleton's own extent. The gap
between the grey and magenta boxes is the waste; on BANC's `5th-LNv` it is 1846×570 against 970×374.

## Two limitations of what exists on disk, reported rather than routed around

* **FAFB has no single-neuron source.** The only per-neuron PNGs on disk are male-CNS's (6, from `45`)
  and BANC's (22, from `22`), and both are *already* cropped to the mesh box — so a crop scheme can be
  evaluated inside them, but nothing outside that box can be recovered. A full-frame single-neuron
  source for all three would need a fresh `04`/`12` render.
* **The "per-layer" export is not a second kind of image.** All 21 `individual_profiles/front_<TYPE>.png`
  files are byte-identical to their type-group PNG in all three volumes (63 of 63), because `04` keys a
  profile by its trace label — so the "type group" and the per-layer file are the same pixels, and the
  test says so instead of showing the same image twice.

## Script, outputs, grade

```
python analysis/50_cropping_test.py            # --only FAFB,MCNS,BANC  --ref-type 5th-LNv
```

`analysis/50_cropping_test.py` reads pixels only — no DROCAT call is made — and imports
`05.content_bbox` (so the crop census cannot disagree with the function under review) and
`08.caption_font` (so the on-image text is drawn by the one font probe in the repo that asks the TTF
whether it can really draw the glyph). Outputs: the marked PNGs and `cropping_test.pptx` in
`data/raw/cropping_test/` (git-ignored, per §3 — this is a test, not a deliverable), and
`midline_measurement.json` here (a copy sits beside the images).

DROCAT `2fa5f7d`, `drocat_dirty: false` — the same clean tree `46`'s header-route figure was graded
on, though nothing here depends on DROCAT's code path.

## Next, once the lines are confirmed

Missions ② and ③ go into this same script and the same deck. Four things need the user's answer
first, all recorded in `midline_measurement.json` as open rather than decided: what "1/3 width" is a
third *of*, what "2 % padding" is a percentage *of*, whether the eventual fix is the crop function
itself (exclude the template hue from `content_bbox`, which would make today's crop equal mission ③)
or only these test images, and whether to re-render full-frame single neurons so FAFB can be tested
on the same footing as the other two.

## Second pass, same folder: missions 2, 3 and 4, and the `l-LNv` exclusion

**The user answered all four questions and added a fourth mission.** ① yes — a third of the
**template's** width each side of the midline; ② yes — two thirds of the **template's** height from
the template's own top edge; ③ **2 % of the source image**, "for consistency" (not 2 % of the
skeleton box, which was my proposal); ④ the test stays independent of `04`/`05`, but because the crop
may later be used in other exports, **write a standalone `crop_guide.md` recording the pipeline in
detail**; ⑤ **render nothing** — stay on the pixels that exist; ⑥ test with more neurons. And:
**"mission 4 silhouette should only include clock neurons without the l-LNv."**

**Mission 4 is new and it is the one the exclusion defines.** The box is the outline rectangle of the
volume's validated clock neurons — the union of its type-group renders — plus the same 2 % padding,
and it exists only because mission 1 established that the camera is content-independent, so 21
separately-rendered cells share one coordinate system and their boxes can be unioned at all. The
union is computed **two ways and gated equal**: the union of the per-type boxes, and the box of the
composed skeleton masks.

**Excluding `l-LNv` is the difference between a population frame and a picture of the brain.**
Measured, the box shrinks from 1337→948 px wide (FAFB), 1271→909 (male-CNS), 1562→1007 (BANC), and
the median area it keeps of the frame falls from 18.5 %→11.3 %, 19.4 %→12.4 %, 17.5 %→9.6 % — i.e.
with `l-LNv` in, mission 4 is barely smaller than today's mesh crop, which was the complaint. The
cost is published rather than hidden: mission 4 now cuts exactly one cell, the excluded one, by
**30.5 %** (FAFB), **23.7 %** (male-CNS), **60.3 %** (BANC) of its ink, and the strips still show
`l-LNv` so the exclusion can be judged rather than taken on trust. The gate that enforces the claim
is that mission 4 must cut **nothing** among the 20 layers it does include.

**Who sets the frame's edges now** — published so the next exclusion is measured rather than
guessed: `APDN3` sets the left edge in all three volumes and the right in two; `DN1a`/`LNd_CRY−` the
top; `DN1a`/`APDN3`/`5th-LNv` the bottom. So `APDN3` is the next widest layer, and the per-layer
neuron counts behind each edge are in the JSON (`per_layer_neurons`, from `26`/`35` by `settled_type`
and from `03`'s groups for FAFB — the run refuses if a render's own marker and that table disagree).

**What the fixed frames cost, which was the point of testing more neurons.** Across the 21 type-group
cells per volume, mission 2 cuts skeleton ink in **8 (FAFB), 6 (male-CNS), 6 (BANC)** cells — and in
every volume the worst is `l-LNv`, at 52.5 %/56.8 %/65.0 % of its ink. The next-worst cell loses
5.6 % or less. Mission 3 cuts nothing (asserted), mission 4 cuts only the excluded layer. Median area
kept of the frame: m2 6.9/7.3/8.1 %, m3 5.6/6.2/5.4 %, m4 11.3/12.4/9.6 %, against today's
13.2/16.0/17.8 %. That is the decision table, and it says the lateral neurons are where a fixed
frame breaks — which is also why mission 2, unlike mission 4, still truncates `l-LNv` badly; the
record leaves that as an open question rather than extending the exclusion without being asked.

**Three gates caught real defects in this pass, and each changed the code rather than the data.**

1. *A box convention.* `bbox()` returned `(x0, x1, y0, y1)` while the crop code assumed PIL's
   `(x0, y0, x1, y1)`. The population-box cross-check refused immediately — union of boxes
   `[939, 559, 2275, 1213]` against composed pixels `(939, 559, 2275, 1213)`, same numbers, different
   meaning. AGENTS §7 records this trap twice already (`04`'s `_compute_unified_crop_bounds`), and the
   fix was to make PIL order the single convention in the file and say so in `bbox`'s docstring.
2. *A frame applied in the wrong coordinate system.* The volume-level frames were being placed on
   single-neuron portraits in render pixels — meaningless on a 1332×790 crop, and the drift gate
   reported 936 px. The fix is §4 of the guide: a frame travels as a fraction of the template's own
   extent, and the projection must be an exact identity on the renders it was measured from.
3. *An anchor that was not the anchor.* Projecting a group cell through its **own** measured mesh box
   moved the frame by 1–2 px, because that box carries the cell's neuron skirts — the same
   skirt-contamination mission 1 had to pool away. Group cells now anchor on the volume's consensus
   template box (identity, 0 px over all 63 renders); portraits anchor on their own, and what is
   gated there is that the projected **midline** still lands on the image's own mirror fit — measured
   0 px on all 6 male-CNS portraits and 1 px on all 22 BANC portraits, which is the portability claim
   mission 1 had only spot-checked on one image each.

**Deliverables of this pass** (all under the git-ignored `data/raw/cropping_test/`): 273 crops in
`crops/`, 91 full-size overlays in `marked/`, **91 strips** in `strips/` (one PNG per source image —
the frame with all four boxes, and the three crops beneath it at native scale), three
`summary_<VOL>.png` cost tables, and `cropping_test.pptx` at 99 slides / 37 MB. Sources tested: all
21 type-group cells per volume (63) plus the 6 male-CNS and 22 BANC single-neuron portraits — 91
images, three schemes each. FAFB contributes no portraits because none exist on disk, and that is
stated on its summary slide rather than left as a silent gap.

**Two legibility defects found only by looking**, both in the drawn text rather than the geometry,
and both the same class of trap §7 already records for preview captions: the strip's three crop
captions ran under each other, because a column was as wide as its panel but the caption is ~60
characters — each column is now as wide as its own caption; and the box labels on a 3200-px render
overprinted one another, because the caption size follows the image width while the lanes were a
fixed 30 px — lanes are now spaced by the font's own height. The deck was also verified structurally
(100 slides, 99 pictures, none overflowing the slide) rather than assumed to compose because the
builder was unchanged.

**`crop_guide.md`** at the repo root is the standalone record the user asked for: the ink split, the
midline method and its noise floor, the four frame definitions in boxes *and* fractions, the
projection recipe, the cost tables, the five gates worth carrying into an export, and the alternative
root-cause fix (drop the template hue from `content_bbox`, which makes today's crop equal mission 3 in
one place) written as the option to weigh when the crop is promoted from test to pipeline.

DROCAT `2fa5f7d`, `drocat_dirty: false` again for this pass; no DROCAT call is made in either pass.

## Third pass, same folder: mission 5, the two plate blocks

**The user's fifth mission named two blocks** — "write the crop groups by the combined silhouettes
(symmetric by the brain midline with acceptable lateral padding): 1. wide: `[5th-LNv, LNd_*, s-LNv,
DN1a, APDN3, l-CPDN3, s-CPDN3A]` 2. dorsal: `[LPN, DN1p*, DN2, s-CPDN3B/C/D/E]`". Each block gets one
frame, fitted to **its own members' combined silhouette** rather than to a rule about the template.

**The lists are kept as the user wrote them, and `LNd_`/`DN1p` stay prefixes.** `resolve_group`
expands them against each volume's own layer names and refuses on a token that matches nothing, so a
letter renamed in a future roster moves the group instead of silently dropping out of it. Resolved,
the blocks are 9 and 11 layers — and they turn out to be **exactly mission 4's population**: 9 + 11 =
20 = the 21 renders minus the excluded `l-LNv`, disjoint. That is gated, not observed, because the
whole point of a per-block frame is that no letter is cropped by a box never measured for it; a 22nd
layer in a future roster would otherwise be plated blind.

**Symmetry takes the wider lateral extent and mirrors it, so the frame can only add.** `half = max(mid
− union.x0, union.x1 − mid)`, then the same 2 % of the source image on every margin, so the padding
cannot undo the centring. The cost of the mirror is published per block as
`added_px_on_the_short_side`: **1 / 14 px** (FAFB wide / dorsal), **70 / 8 px** (male-CNS), **18 / 0 px**
(BANC) — worst case 6 % of that frame's width, on male-CNS's wide block, whose silhouette centre sits
35 px left of the brain's own line. The gate that makes "acceptable" mean something: **none of the 60
member crops may lose a single pixel of its own ink to its block's frame**, and none does.

**Three findings the measurement gave rather than the design.**

1. **The wide block IS mission 4's outline.** Its combined silhouette equals the mission-4 box in all
   three volumes (`wide_silhouette_equals_m4_box`), so the 11 dorsal layers contribute no extreme to
   the population at all. The wide frame differs from mission 4's padded frame only by the widening
   symmetry asked for: +1 px left (FAFB), +70 px right (male-CNS), +18 px right (BANC), nothing on
   either horizontal margin.
2. **The two frames are not two halves of the brain.** The dorsal frame nests **strictly inside** the
   wide one in every volume, with the four `shrink_px` edges in the JSON. Consequence for a plate: the
   blocks have different aspects — 1.79 / 1.60 / 2.37 for wide against 2.42 / 2.25 / 2.79 for dorsal —
   so stacking them gives rows of different heights, which `05`'s one-box-per-column layout does not
   do today. Recorded as a layout fact, not smoothed over.
3. **Each member is individually near the line**, which is what makes a mirrored box a fair frame
   rather than a fudge: over the 60 members a skeleton-box centre sits a **median 9.5 px** from
   the midline and at most **41.5 px** (male-CNS `APDN3`), against frames 1027–1153 px wide.

The first reading of that third number was wrong, and the correction is the pass's own lesson:
I sorted the offsets and took the largest **positive** one, which returned 27 px (`DN2`) — the
offsets are signed, and most of the wide ones are negative. A statistic on a signed quantity is
taken on `abs(x)`, and a quoted maximum should name the member it belongs to so it can be
re-checked (here: `per_member.APDN3.own_box_centre_minus_midline_px = -41.5`).

**A gate of my own printing disagreed with a correct artifact, and it was the gate that changed.** The
first run reported `wide silhouette == m4 box False` while printing the same four numbers on both
sides: `bbox()` returns a tuple and the report stores lists, so Python compared across types. AGENTS
§7's rule — suspect the checker that refuses a measured-correct artifact — applies to a printed
boolean exactly as to a raised `SystemExit`; the comparison is now made on the same type on both
sides, and the run reports `True` for all three volumes.

**Deliverables of this pass** (still all under the git-ignored `data/raw/cropping_test/`, still no
re-render): 6 panels in `groups/` — per volume and block, a `_silhouette.png` (the combined silhouette
with its own box, the symmetric frame and the midline drawn on it) and a `_members.png` (that panel
above every member cropped by the shared frame at native scale, so the cells of a block are directly
comparable) — 60 mission-5 crops in `crops/`, and `cropping_test.pptx` grown from 99 to **105 image
slides** (39 MB), verified structurally: 106 slides, 105 pictures, 0 overflowing the slide. The six
group slides sit with their own volume, immediately after its cost table.

`crop_guide.md` §3 is now **five** frames, with mission 5's tables, the three findings and the
re-derive recipe (`M5_GROUPS`, `resolve_group`, `symmetric_frame`, `group_stage`); §7 counts the deck
as 105 image slides and the header names `groups/` among the test images.

DROCAT `2fa5f7d`, `drocat_dirty: false` for this pass too; the run reads pixels and makes no DROCAT
call in any of the three.

## Fourth pass, same folder: the schemes were NAMED

**The user's request: "name and index these crop schemes properly, so I can assign the usage easily and
you know which to use."** The schemes had been carrying their mission numbers — `m2_frame`,
`m3_skeleton`, `m4_population`, `m5_group` — which say *when each was asked for* and nothing about
*what it does*. A name that cannot be used in a sentence cannot be assigned, so the vocabulary is now
named for **what the box is fitted to**:

| name | was | the box is fitted to |
| --- | --- | --- |
| `mesh` | "today's crop" (the baseline, not selectable) | the rendered template ink |
| `anatomical` | `m2_frame` | the template's own extent and the fitted midline |
| `skeleton` | `m3_skeleton` | that image's own skeleton ink |
| `population` | `m4_population` | the volume's validated clock population except `l-LNv` |
| `block-wide` / `block-dorsal` | `m5_group` (one name for two blocks) | a plate block's combined silhouette |

**The index is data, not prose.** `50.CROP_SCHEMES` holds one entry per scheme with `asked_as` (the
mission, kept as provenance), `fits`, `scope`, `rule`, `pad`, `cuts`, `selectable` and `usage`;
`main()` publishes the dict **verbatim** into the measurement JSON as `_scheme_index`, and
`crop_guide.md` opens with the same rows as a table. That is deliberate: an index written only in a
Markdown file is a claim about the code that the code can contradict, and this repo has already paid
for two scripts joined by prose (AGENTS §7). **`usage` says PROPOSED on every selectable row** and
nothing in the pipeline reads it — the user assigns usage, and until then an unassigned usage must not
read as a decision that was made.

**Key map, for the three passes above.** They keep their mission wording as the point-in-time record;
the bytes they cite have these names now: `crop_schemes.m2_frame` → `crop_schemes.anatomical`,
`crop_schemes.m4_population_box` → `crop_schemes.population`, `per_cell.*.m3_clamped_px` →
`skeleton_clamped_px`, `mission5_groups` → `block_groups` (each entry carrying its own `scheme`),
`relation_to_mission4` → `relation_to_population`, `m4_unpadded_box`/`m4_padded_box` →
`population_box`/`population_padded_box`, `wide_silhouette_equals_m4_box` →
`wide_silhouette_equals_population_box`, and in the code `M2_HEIGHT_SHARE`/`M2_HALF_WIDTH_SHARE` →
`ANATOMICAL_*_SHARE`, `M4_EXCLUDE` → `POPULATION_EXCLUDE`, `M5_GROUPS` → `BLOCK_GROUPS`,
`m2_frame()` → `anatomical_frame()`. Crop files are now
`<VOL>__<kind>_<layer>__<scheme>.png`, so all 333 crops of one scheme are one glob.

**Two defects found only by looking, both in drawn text.** Markdown backticks are not typography: PIL
painted them and python-pptx would have too, so the on-image legend read as \``mesh`\` — drawn text now
carries the bare word, and backticks stay in code and in this file. And the cost table's scheme column
was sized at 16 characters for the old `m4_pop(-l-LNv)`, so the new `population(-l-LNv)` tag ran
straight into its own count column (`population(-l-LNv)1/21`); the column is 20 now, and the widened
table was re-inspected rather than assumed to fit.

**What the sweep touched, and how it was proved complete.** The rename is mechanical in places, so it
was done with counted substitutions and then checked two ways: `grep` for every mission-numbered token
in the script returns only `asked_as` strings and comments that are genuinely historical, and
`python -m pyflakes` stays clean — which caught the one real hazard of a sweep like this, the new
`{scheme}` in the block crop filename before `scheme` was bound in `group_stage`. The run was then
EXECUTED three more times (once per fix) and every measured number came back byte-identical to the
third pass: same frames, same costs, same 105 image slides. **A naming pass that changes a number is a
bug, not a rename.**

DROCAT `2fa5f7d`, `drocat_dirty: false`; no DROCAT call and no re-render in any of the four passes.

## Fifth pass, same folder: `50` widened for the gallery, and one instrument defect caught on the way

`52` (the crop-scheme gallery) needs three things from this script that it should not re-derive, and
one of them turned out to be a measurement the file had never made. **No measured value moved**: the
JSON was diffed before and after, and it reports **0 changed values, 0 removed keys, 15 added** — the
rule that a plumbing pass which changes a number is a bug, checked rather than asserted.

1. **`block_groups.<block>.as_fraction_of_template`** (+ `as_fraction_unpadded`). The block frames
   were published only in render pixels, while §4's whole argument is that the FRACTION is the
   portable form; a consumer could have re-derived it, which is exactly the "two scripts joined by
   prose" shape. One key per block, computed by the same `to_fraction` the fixed frames use.
2. **`block_of(layer)`** — "which block plates this letter?" is a different question from
   `resolve_group`'s "expand these tokens against this roster", and the second cannot answer the
   first: called with one name and a one-element roster it trivially succeeds and proves nothing. Two
   lines over the same `BLOCK_GROUPS` prefix rule, returning zero or two hits rather than raising,
   because "no block" is a real answer (`l-LNv`) that the gallery has to print.
3. **`mark_boxes(..., schemes=, rgb=)`** — it looped `SCHEMES`, which holds only the three fixed
   frames, so a `block-*` frame could not be marked without copying the function and its legend.
   Defaults preserve every existing call site and every existing byte.
4. **`crop_schemes.ink_measure`, and the defect it caught.** The plan's caveat said `dev > 90` keeps
   ~60 % of a male-CNS portrait's arbor and ~33 % of a BANC one, from two spot samples. Making that
   reproducible inside the script first produced **10.95× with a NEGATIVE box growth** — an "arbor"
   smaller than the core it was supposed to contain. The cause was the instrument: it was subtracting
   `consensus()`'s own mask, which counts the **3..90 band**, and a pixel where a neuron's dark core
   sits is still mesh in the other 20 cells, so the band mask calls it template and the subtraction
   removes the neuron itself. The fix is a second consensus over the same cells counting **any ink
   above `05`'s threshold** — `consensus(files, share, mask_of=...)`, with the reason written into
   that function's docstring, because the two consumers ask different questions of the same word.
   Measured across all 28 portraits, and it does not match the spot sample the plan quoted:
   **male-CNS median 2.25× the core (range 1.49–3.13, box grows ≤13 px), BANC median 1.57×
   (1.09–3.47, box ≤3 px)** — so the ORDER is the reverse of what two images suggested, and the
   extent is even safer than reported. FAFB contributes no row, because it has no portrait on disk,
   and the key says so rather than printing an empty dict.

DROCAT `2fa5f7d` with **`drocat_dirty: true`** on this pass — a sibling session has the toolkit's UI
and `src/` files modified mid-session. Nothing here reads the toolkit (the run reads pixels and
imports `05`/`08` from this repo), but §5 grades the tree, so the JSON copy beside these images is a
working measurement until the tree is clean and the run is repeated. The numbers themselves are
unchanged from the clean fourth pass, which is the point of the 0-changed diff.

## Sixth pass (same day) — a published string repaired, and DROCAT moved underneath the run

The docs sweep read the `ink_measure.rule` string back out of the JSON and found it malformed: an
unclosed parenthesis and a swallowed clause — `The extent is safe (the box moves by single-digit
pixels, inside the SHARE is not comparable across volumes.` The guide and `AGENTS.md` carry the correct
wording, so the two had quietly diverged from the measurement file they cite. One edit in
`50_cropping_test.py`'s literal, then the run again:

* **the diff proves it changed nothing but words**: 2 leaves changed, both that `rule` string (male-CNS
  and BANC), **0 added, 0 removed, and no number moved** — the same proof shape as the fifth pass's
  0-changed/15-added diff, and the reason a string repair is allowed to re-run a measurement at all.
* **DROCAT moved between the passes**: the fifth ran on `2fa5f7d`, this one on **`e642ce3`**, still
  **`drocat_dirty: true`** (the sibling session's `src/` and `ui/` edits are live and it has since
  committed what it had). The provenance file beside this record therefore names a different commit
  from the one the passes above cite, and that is the honest state: `provenance.json` records the tree
  the LAST run used, the record's sections name the tree each pass used. Nothing in this run imports
  the toolkit, and the byte-level evidence that the move is irrelevant here is the 2-leaf diff itself.

DROCAT `e642ce3`, `drocat_dirty: true`.

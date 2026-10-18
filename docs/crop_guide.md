# `crop_guide.md` — how a profile cell is cropped in this project

> **Moved 2026-10-18:** this guide lives in `docs/` with `color_guide.md` and
> `type_order.md`; it was written at the repo root on 2026-10-09. Older records
> that say "at the repo root" describe that day, not this folder.

A standalone, reusable record of the crop rules worked out on 2026-10-09, for use beyond the test
that produced them. It is written to be applicable to **any** rendered skeleton image — the plate,
the population overlays, the validation-expansion portraits, or a future export — so every rule is
given three ways: what it means, the number it produces per volume, and how to re-derive it.

Producer: `analysis/50_cropping_test.py` (the measurement) and `analysis/52_crop_scheme_gallery.py`
(§10-§12's named-neuron pages, which it renders and APPENDS to
`figures/type_mapper-validation-expansion.pptx`). `python analysis/50_cropping_test.py` re-runs the
first and makes no DROCAT call; the second reads the first one's JSON and DOES render, through
DROCAT's skeleton backend.
Measurement: `records/2026-10-09_type_mapper-cropping-midline-test/midline_measurement.json`
(a copy sits at `data/raw/cropping_test/midline_measurement.json` beside the test images).
Test images: `data/raw/cropping_test/` — `strips/` (one PNG per source image: the frame with all
four boxes drawn plus the three crops beneath), `crops/` (each crop at native resolution),
`marked/` (full-size box overlays), `groups/` (the `block-*` schemes: each block's combined silhouette and
its member grids), `summary_<VOL>.png` (the cost tables), `cropping_test.pptx`.

Everything below was measured on the renders that already exist. **No image was re-rendered for
this**, and nothing in `04`/`05` was changed: the test is independent of the pipeline, as the user
asked, and §8 is where the two meet again.

---

## The scheme names — assign from this table

A scheme is named for **what its box is fitted to**, never for the mission that asked for it. The
mission numbers are provenance and live in `asked_as`; the name is the handle the user speaks when
assigning a crop to a deliverable, so it has to survive being used in a sentence ("plate the block
pages with `block-wide`"). The authority for every row below is `CROP_SCHEMES` in
`analysis/50_cropping_test.py`, which the run also publishes verbatim into the measurement JSON as
`_scheme_index` — so this table, the JSON and the code are one derivation and cannot drift.

| name | asked as | the box is fitted to | scope | padding | what it may cut | usage |
| --- | --- | --- | --- | --- | --- | --- |
| `mesh` | today's crop | the rendered **template** ink | per image | none | nothing — it shows the whole brain, which is the complaint | **baseline only**, not selectable |
| `anatomical` | mission 2 | the **template's extent** + the fitted midline | per volume | none | `l-LNv` by 52–65 %; 6–8 cells of 21 | PROPOSED: a fixed anatomical window, where one frame for every type matters more than every arbor intact |
| `skeleton` | mission 3 | **that image's own** skeleton ink | per image | 2 % of the source image | nothing (gated) | PROPOSED: single-neuron portraits — one image, one arbor |
| `population` | mission 4 | the volume's **validated clock population** except `l-LNv` | per volume | 2 % of the source image | nothing among its 20 layers; the excluded `l-LNv` only | PROPOSED: the type-group plate and the population overlays |
| `block-wide` | mission 5 (`wide`) | a **plate block's** combined silhouette, mirrored about the midline | per volume + block | 2 % of the source image | nothing among its 9 members (gated) | PROPOSED: the lateral/ventral rows — 5th-LNv, the LNd series, s-LNv, DN1a, APDN3, l-CPDN3, s-CPDN3A |
| `block-dorsal` | mission 5 (`dorsal`) | as `block-wide`, and it nests **inside** `block-wide` | per volume + block | 2 % of the source image | nothing among its 11 members (gated) | PROPOSED: the dorsal rows — LPN, the DN1p series, DN2, s-CPDN3B/C/D/E |

Three rules for using the names:

* **PROPOSED means unassigned.** Nothing in the pipeline reads the `usage` column; a scheme becomes a
  deliverable's crop only when the user names it, and until then the word "PROPOSED" in the JSON is
  the honest state.
* **A frame travels as a fraction, not as pixels** (§4). `anatomical`, `population`, `block-wide` and
  `block-dorsal` are volume constants; `skeleton` is per image by definition.
* **Only `mesh` is what exists today.** The other five are measured on the same renders, so switching
  a page to any of them is a compose-time change, not a re-render.

## 1. The two classes of ink in a render, and how to tell them apart

Every profile render (`data/raw/skeleton_profiles/<producer>-<stamp>/<VOL>/<TYPE>.png`, 3200×1800)
holds two kinds of non-white pixel: the **template** (the brain mesh, drawn at `04.MESH_ALPHA` = 0.02
in the volume's own hue) and the **skeleton** (the neurons, at `04.NEURON_ALPHA` = 0.6 in the type's
palette colour). They separate cleanly by how far a pixel is from the image's own corner colour:

```python
bg  = image.getpixel((1, 1))                      # what 05.content_bbox measures against
dev = np.abs(np.asarray(image) - bg).max(axis=2)  # levels off white
template = (dev >= 3) & (dev <= 90)
skeleton = dev > 90
```

Measured percentiles of `dev` over non-white pixels — FAFB p50/p90/p99 = 10/19/96, male-CNS
9/26/116, BANC 9/11/66 — so the cut at 90 sits in the gap, and the run refuses if the skeleton mask
ever exceeds 10 % of the template mask (a leak would move everything downstream).

**What the cut is, and what it is not.** `dev > 90` is the arbor's **dark core**. On a group render
that is a clean separation; on a single-neuron portrait the neuron's own faint tail falls below 90, so
the mask holds only part of the arbor — measured against an honest arbor (the `> 12` ink minus the
volume's own ≥90 % all-ink consensus mesh, shifted by the template-box difference, which is exact:
male-CNS dx −936 dy −492, BANC dx −683 dy −585) the arbor holds **1.49–3.13× the core on male-CNS
portraits (median 2.25) and 1.09–3.47× on BANC ones (median 1.57)**, and the **box** moves by ≤13 px
and ≤3 px respectively. Two consequences, and they pull in opposite directions:

* **the geometry is safe** — a frame fitted on the core, or a crop padded from it, is within a few
  pixels of one fitted on the arbor, and the 2 % padding (27 px sideways on a portrait) swallows that;
* **the percentages are not comparable** — every `skeleton_pct_cut` in the JSON is a share of the
  core, and the core-to-arbor ratio differs by volume, so a male-CNS percentage and a BANC percentage
  are measured by different instruments. §6's rule for areas now applies to ink shares too.

The subtraction errs one way and the guide says so: it is a **floor** on the arbor, not a ceiling —
where a process runs along the dense mesh, the consensus removes the process with the mesh (measured
across `52`'s 53 gallery rows, the ratio runs 0.49–3.28×). That is why the gallery gates containment
on **both** masks: neither bounds the other.

**The fact that started this.** `05.content_bbox()` keeps pixels more than **12** levels off white.
The mesh is drawn at alpha 0.02, which is ~4 levels — but its triangles overlap, and where they do the
accumulated ink clears 12. Measured on all 63 renders: `05.content_bbox` equals the box of >12-level
ink to within **0 px on every edge**, and that box is the brain, not the neuron. So today's crop is
the mesh outline, and **median 73 % of a cell's area carries no neuron ink** (range 21 %–95 %;
crop ÷ skeleton box: FAFB 1.3×–10.2× median 3×, male-CNS 1.3×–13.6× median 3×, BANC
1.8×–20.2× median 5×). Nothing is clipped — every skeleton box sits inside its template box — so a
new frame can be chosen freely rather than having to recover lost pixels.

## 2. The midline

The brain's middle line is **the axis that best maps the template silhouette onto its own mirror
image**, scored as the IoU of the two over candidate axes at 1 px steps. It is not the image centre
and not the silhouette's bounding-box centre:

| volume | **midline x** | fraction of the template's width | template bbox (x0, y0, x1, y1) | ink centroid | foramen | template bbox centre | image centre |
| --- | --- | --- | --- | --- | --- | --- | --- |
| FAFB | **1614** | **0.5067** | 930, 556, 2280, 1217 | 1613 | 1622 | 1605 | 1600 |
| male-CNS | **1605** | **0.5024** | 964, 521, 2240, 1253 | 1604 | 1608 | 1602 | 1600 |
| BANC | **1530** | **0.4450** | 709, 614, 2554, 1183 | 1572 | 1531 | 1632 | 1600 |

Two things to know before using these:

* **BANC is why a fit is needed.** Its dorsal template reaches ~63 px further right than left, so the
  bbox centre is **102 px** and the image centre **70 px** to the right of the brain's own line. A box
  built on either would be asymmetric about the brain by ~5 % of its width. The **foramen** — the
  centre of the largest white hole the silhouette encloses, an independent anatomical landmark —
  lands 1 px from the fit, which is the cross-check that the fit is measuring the organ and not the
  silhouette's mass. FAFB and male-CNS sit near their centres (+9, +3 px), so the trap is invisible
  unless it is measured.
* **The estimator is the consensus, not a single cell.** One cell's fit wanders 2–4 px across a
  volume's 21 cells, and removing the neuron halo (dilating the skeleton mask out by 2/4/6 px and
  subtracting) does **not** tighten it — that explanation was tested and rejected. What works is
  pooling: the exporter's camera is content-independent, so the template lands in the same pixels in
  every cell while each cell's neurons differ, and the ink present in **≥90 % of a volume's cells** is
  the mesh with the skirts averaged away. That estimate is stable to ±1 px (the IoU plateau) and
  identical at share 0.90/0.95/1.00 for FAFB. Per-cell fits remain the cross-check, gated: the
  consensus axis must lie inside the per-cell range.

## 3. The frames, per volume

All boxes are `(x0, y0, x1, y1)`, inclusive, in the 3200×1800 render's coordinates. The fraction form
is relative to the **template bbox** of that volume and is the form that travels (§4).

### `mesh` — the box the plate uses today
`05.content_bbox` on the whole render. Keeps median 13.2 % (FAFB) / 16.0 % (male-CNS) /
17.8 % (BANC) of the frame. Included as the baseline, not as an option.

### `anatomical` — the fixed anatomical frame (mission 2)
> top **2/3 of the template's height**, from the template's own top edge, and **midline ± 1/3 of the
> template's width** — symmetric about the midline, not about the image.

| volume | box | size | as fractions of the template |
| --- | --- | --- | --- |
| FAFB | 1164, 556, 2064, 997 | 901×442 | 0.1732, 0.0, 0.8394, 0.6662 |
| male-CNS | 1179, 521, 2031, 1010 | 853×490 | 0.1684, 0.0, 0.8356, 0.6671 |
| BANC | 915, 614, 2145, 994 | 1231×381 | 0.1116, 0.0, 0.7779, 0.6667 |

It always fits inside the frame, and the padded variants below never needed clamping
(`clamped_px` is 0 on all four edges in all three volumes).

### `skeleton` — the image's own box (mission 3)
> the minimal rectangle of **that image's** skeleton ink, plus **2 % of the source image** on each
> margin — 64 px sideways and 36 px top/bottom on a 3200×1800 frame.

The denominator is the image, not the arbor, on the user's instruction "for consistency": one rule,
one pixel margin, so a small neuron is not padded proportionally less than a large one. It cuts no
ink by construction, and the run asserts that.

### `population` — the population frame (mission 4)
> the outline rectangle of **all validated clock neurons of the volume except `l-LNv`**, plus the same
> 2 % padding.

| volume | box before padding | padded | as fractions of the template (padded) | neurons inside |
| --- | --- | --- | --- | --- |
| FAFB | 1141, 559, 2088, 1089 | 1077, 523, 2152, 1125 | 0.1088, −0.0498, 0.9045, 0.8595 | 234 of 242 |
| male-CNS | 1116, 524, 2024, 1142 | 1052, 488, 2088, 1178 | 0.0689, −0.0450, 0.8802, 0.8963 | 237 of 245 |
| BANC | 1018, 625, 2024, 1038 | 954, 589, 2088, 1074 | 0.1327, −0.0439, 0.7470, 0.8070 | 192 of 198 |

The padded box's top fraction is **negative** by design: 2 % of the image is more than the gap
between the population's top and the template's top, so the frame reaches slightly above the
template. That is the padding doing its job, not an error.

**Why `l-LNv` is excluded** (the user, 2026-10-09): it is the one letter whose arbor spans both
lateral halves, and including it makes the population frame indistinguishable from the whole brain —
which is what today's mesh crop already does. Measured effect of the exclusion:

| volume | `population` box width, with `l-LNv` | without | median area kept of the frame |
| --- | --- | --- | --- |
| FAFB | 1337 px | **948 px** | 18.5 % → **11.3 %** |
| male-CNS | 1271 px | **909 px** | 19.4 % → **12.4 %** |
| BANC | 1562 px | **1007 px** | 17.5 % → **9.6 %** |

**What the frame is built from, and who to check next.** The box is the union of the 20 kept
type-group renders, computed two ways and gated equal: the union of the per-type boxes, and the box of
the composed skeleton masks. The population it encloses is named by the renders' own markers —
male-CNS `marker_MCNS_neurons = 245` (the `26` route population), BANC `marker_BANC_neurons = 198`
(`27`'s 197 + `35`'s verified addition), and FAFB from `03`'s groups file (242 measured against the
§0 expectation of 242). Per-layer neuron counts come from the same tables (`settled_type` for the
mapped volumes, `fafb_bodyIds` for FAFB), and the run refuses if the marker and the table disagree.
After removing `l-LNv`, the frame's edges are set by:

| volume | left | top | right | bottom |
| --- | --- | --- | --- | --- |
| FAFB | APDN3 | DN1a | APDN3 | DN1a |
| male-CNS | APDN3 | DN1a, LNd_CRY− | s-LNv | APDN3 |
| BANC | APDN3 | DN1a, LNd_CRY− | APDN3 | 5th-LNv |

So **`APDN3` is the next widest layer in all three volumes** — if the frame is still too generous,
that is the measured next candidate, and the numbers behind it are `edge_setters` in the JSON.

### `block-wide` / `block-dorsal` — the two plate blocks (mission 5)
> the user's two blocks of 2026-10-09, each cropped to **its own members' combined silhouette**, made
> symmetric about the midline with acceptable lateral padding, then padded by the same 2 %.

| block | as written | resolves to (all three volumes carry the same 21 layer names) |
| --- | --- | --- |
| **wide** | `5th-LNv, LNd_*, s-LNv, DN1a, APDN3, l-CPDN3, s-CPDN3A` | 9 layers: 5th-LNv, APDN3, DN1a, LNd_CRY+, LNd_CRY+_ITP+, LNd_CRY−, l-CPDN3, s-CPDN3A, s-LNv |
| **dorsal** | `LPN, DN1p*, DN2, s-CPDN3B/C/D/E` | 11 layers: DN1pA–E, DN2, LPN, s-CPDN3B, s-CPDN3C, s-CPDN3D, s-CPDN3E |

`LNd_` and `DN1p` are kept as **prefixes resolved against each volume's own layer names**, never
typed out per volume, so a letter renamed in the roster moves the group instead of vanishing from it
(`resolve_group` refuses on a token that matches nothing). The two lists turn out to be **exactly
`population`'s layers**: 9 + 11 = 20 = the 21 layers minus the excluded `l-LNv`, disjoint — and that
is a gate, not an observation, because a 22nd letter added to a future roster would otherwise be
cropped by a frame never measured for it.

| volume | block | neurons | combined silhouette | width | centre vs midline | symmetry adds | frame | size | % of frame |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| FAFB | wide | 78 | 1141, 559, 2088, 1089 | 948 | +0.5 px | 1 px | 1076, 523, 2152, 1125 | 1077×603 | 11.3 % |
| FAFB | dorsal | 156 | 1165, 565, 2049, 916 | 885 | −7.0 px | 14 px | 1101, 529, 2127, 952 | 1027×424 | 7.6 % |
| male-CNS | wide | 77 | 1116, 524, 2024, 1142 | 909 | **−35.0 px** | **70 px** | 1052, 488, 2158, 1178 | 1107×691 | 13.3 % |
| male-CNS | dorsal | 160 | 1212, 529, 2006, 870 | 795 | +4.0 px | 8 px | 1140, 493, 2070, 906 | 931×414 | 6.7 % |
| BANC | wide | 71 | 1018, 625, 2024, 1038 | 1007 | −9.0 px | 18 px | 954, 589, 2106, 1074 | 1153×486 | 9.7 % |
| BANC | dorsal | 121 | 1068, 631, 1992, 935 | 925 | 0.0 px | 0 px | 1004, 595, 2056, 971 | 1053×377 | 6.9 % |

Symmetry takes the **wider** of the two lateral extents and mirrors it, so the frame can only ever
add, never cut: the run refuses if any of the 60 member crops loses a single pixel of its own ink to
its block's frame, and none does. The cost of the mirror is the `symmetry adds` column — worst case
70 px on male-CNS's wide block, 6 % of that frame's 1107 px — and it is published per block as
`added_px_on_the_short_side` rather than absorbed into the box.

**Three findings the measurement gave, not the design.**

* **`block-wide` IS `population`'s outline.** Its combined silhouette equals the `population` box in all
  three volumes, so the 11 dorsal layers contribute no extreme to the population at all: the wide
  frame differs from `population`'s padded frame only by the widening symmetry asked for (FAFB +1 px left,
  male-CNS +70 px right, BANC +18 px right, nothing top or bottom).
* **The two frames are not two halves of the brain.** The dorsal frame nests **strictly inside** the
  wide one in every volume (published per volume as `nested_inside_wide_frame`, with the four
  `shrink_px` edges — published rather than gated, because it is a property of these neurons, not
  an invariant the frame has to satisfy). A plate that stacks the blocks therefore gets rows of
  different heights — aspect
  1.79 / 1.60 / 2.37 for wide against 2.42 / 2.25 / 2.79 for dorsal — which is a layout fact for `05`,
  whose columns share one box per column today.
* **Each block's members are individually close to the line**, which is what makes a mirrored box a
  fair frame rather than a fudge: over the 60 members a skeleton-box centre sits a **median
  9.5 px** from the midline and at most **41.5 px** (male-CNS `APDN3`) — against frames
  1027–1153 px wide, so mirroring moves a block's centre by at most ~4 % of its own width.

To re-derive: `BLOCK_GROUPS` holds the two token lists, `resolve_group` expands them against the
volume's renders, `symmetric_frame(union_box, midline, image_size)` mirrors and pads, and
`group_stage` writes the panels (`data/raw/cropping_test/groups/<VOL>__<block>_silhouette.png`, the
silhouette with its box, the symmetric frame and the midline on it) and the member grids
(`<VOL>__<block>_members.png`, every member cropped by that frame at native scale, so the blocks are
directly comparable cell to cell).

## 4. Placing a frame on any image

A frame is defined once per volume in render coordinates, but images of the same brain come in
different framings (the plate cell, the population overlay, a single-neuron portrait at 1332×790 or
1899×627). The portable form is the **fraction of the template's own extent**:

```python
frac = [(b[0]-tx0)/tw, (b[1]-ty0)/th, (b[2]-tx0)/tw, (b[3]-ty0)/th]   # to_fraction(box, template_bbox)
box_in_image = [ax0 + frac[0]*aw, ay0 + frac[1]*ah,                  # from_fraction(frac, anchor)
                ax0 + frac[2]*aw, ay0 + frac[3]*ah]
```

where `anchor` is that image's own template bbox — **except** for a render taken from the same scene
as the frame itself, where the anchor is the volume's consensus template box and the projection must
be an exact identity. That distinction was earned: anchoring a group cell on its *own* measured mesh
box moves the frame by 1–2 px, because that box carries the cell's neuron skirts, and the run's own
gate caught it on the first pass.

Two gates come with the projection, both currently passing:

* **identity on group cells** — 0 px drift on all 63 renders;
* **midline portability on portraits** — the projected midline must land within the noise floor (6 px)
  of that image's own mirror fit. Measured over all 28 portraits that exist: male-CNS 6 of 6 at
  **0 px**, BANC 22 of 22 at **1 px**.

## 5. What each frame costs

Counted as the share of that cell's **skeleton ink** falling outside the frame, over the 21 type-group
cells per volume. `skeleton` is 0 by construction; the interesting column is `anatomical`.

| volume | `anatomical` cuts ink in | worst | next worst | median area kept: anatomical | skeleton | population |
| --- | --- | --- | --- | --- | --- | --- |
| FAFB | **8 / 21** | `l-LNv` 52.5 % | 5th-LNv 5.6 %, LNd_CRY+_ITP+ 3.6 %, DN1a 2.8 %, APDN3 2.6 %, s-LNv 1.3 %, l-CPDN3 0.8 %, s-CPDN3A 0.2 % | 6.9 % | 5.6 % | 11.3 % |
| male-CNS | **6 / 21** | `l-LNv` 56.8 % | APDN3 3.4 %, s-LNv 2.1 %, DN1a 2.1 %, 5th-LNv 1.5 %, LNd_CRY+_ITP+ 0.8 % | 7.3 % | 6.2 % | 12.4 % |
| BANC | **6 / 21** | `l-LNv` 65.0 % | s-LNv 4.0 %, 5th-LNv 2.8 %, LNd_CRY+_ITP+ 1.7 %, APDN3 1.1 %, DN1a 0.9 % | 8.1 % | 5.4 % | 9.6 % |

And `population`, having excluded `l-LNv`, cuts exactly one cell — the one it excludes: **30.5 %** of
FAFB's `l-LNv`, **23.7 %** of male-CNS's, **60.3 %** of BANC's. That cost is published per cell rather
than hidden by dropping the layer from the test, because the strips still show `l-LNv` so the
exclusion can be judged.

Read together, the table says: **the fixed frames are a good fit for 13–15 of the 21 letters and a bad
fit for the lateral ones.** `l-LNv` is the outlier in every volume, and it is the only cell `anatomical`
truncates by more than 6 %.

The `block-*` frames are not in that table because they are **per block rather than per cell**, and
their cost is of a different kind: nothing is ever cut (the run refuses otherwise), and what the
blocks pay instead is the mirror — the `symmetry adds` column of §3's `block-*` tables.

## 6. Area percentages are per-frame

`area_pct_of_frame` divides by the image the box is drawn on. On a 3200×1800 render `skeleton` keeps
~5–6 %; on a portrait that is already cropped to the mesh box the same rule keeps 5–68 %. Compare
percentages only within a kind of source — the comparable quantity across kinds is the fraction of the
template, which is why §3 lists it. **The same rule now covers ink shares**, with numbers: a
`skeleton_pct_cut` is a share of the `dev > 90` core, and the arbor holds 1.49–3.13× that core on a
male-CNS portrait but 1.09–3.47× on a BANC one (§1) — so compare a cut only between two cells of the
same volume and the same kind of source.

## 7. Where the numbers came from, in order

1. `04` renders each type's group and each volume's population overlay at viewport 1600×900, scale 2,
   `brain_mesh='native'`, `MESH_ALPHA` 0.02, `NEURON_ALPHA` 0.6 — see AGENTS §7's plate spec.
2. `05.content_bbox` (threshold 12 against the corner colour) crops every cell → the mesh box, §1.
3. `50` reads those renders, splits template/skeleton by `dev`, fits the midline on the ≥90 %
   consensus mask, builds the five frames, projects them onto every source, crops, and counts the
   ink each frame cuts.
4. The deck `data/raw/cropping_test/cropping_test.pptx` holds 105 image slides: one per source image
   (91), a cost table per volume (3), the midline marks from mission 1 (3 group renders + 2
   portraits) and the six `block-*` panels.
5. `52` then applies the schemes to NAMED neurons (§10) and APPENDS the result to the article's
   validation deck: **two group pages** (male-CNS's 8 groups and BANC's 8, one row per group, each
   group rendered as one scene — §11) and **seven per-neuron row pages** (59 rows), 300 pictures, over
   `22`'s and `45`'s 10 pages. Its pixels are drawn at `neuron_alpha 0.8` in the plate's 21-type
   palette; the pages above it keep the alpha their own render used.

## 8. Applying a frame in an export

The frames are pure geometry on the source PNG, so any exporter can use them without a re-render:

```python
box = from_fraction(FRAMES[volume][scheme], anchor_template_bbox(image))
image.crop(box).save(out)                     # clamp to image bounds, and report the clamp
```

For a **new** image of a volume already in §3, the only thing to measure is its template bbox — the
midline and the frames are volume constants. For a volume not measured yet, run §2's fit first: do
not borrow another volume's fraction, BANC's 0.4450 against FAFB's 0.5067 is a 5 % error.

What to gate, copied from `50` because each of these caught something real:

* the projection must be an identity on the renders the frame was measured from (≤1 px);
* a fixed frame must not cut any layer it claims to enclose (`population` and its 20 layers, and each
  `block-*` frame and its members);
* a padded frame's clamp to the image edge must be reported, never absorbed;
* the skeleton mask must stay under 10 % of the template mask, or the ink split is leaking;
* the population behind a frame must be named by the render's own marker and agree with the table
  that settles those neurons.

**The alternative, and why it is not taken here.** The root cause is that `content_bbox` counts the
mesh. Excluding the template's hue from it — or raising its threshold — would make today's crop equal
`skeleton` automatically, in one place, for every existing page. That is a smaller change than adding
a crop stage, but it is a change to `05` and therefore to every plate built since, and the user asked
for this test to stay independent. It is recorded here as the option to weigh when the crop is
promoted from test to pipeline.

## 9. Known limits of what exists on disk

* **FAFB has no single-neuron source.** Measured on 2026-10-09 (this bullet's first number was stale
  the day it was written, which is why it now says how it was counted): **59 per-neuron images exist,
  36 male-CNS and 23 BANC** — `45`'s `smp227_portraits` (6), `double_portraits` (4) and `portraits`
  (26 route_added), `22`'s `annot12/portraits-full` (22), and SMP540 as
  `addition/full.png`. There are also 38 `front_<TYPE>_<bodyId>.png` scene profiles under
  `data/raw/skeleton_profiles/type_mapper-validation-expansion-*/`, which are the same neurons
  rendered per scene and add no pixels outside the mesh box.
* **Every one of them is already cropped to the mesh box**, so a frame can be evaluated INSIDE them
  but nothing outside can be recovered — and the practical consequence, measured by `52`, is that
  `mesh` on such a file reproduces the file (which is why the gallery shows four framings rather than
  three) and that a `population` or `block-wide` frame reaches **4 px above** the top of a male-CNS
  portrait and is clamped there. The clamp is published per crop; no arbor reaches that high.
* **`individual_profiles/front_<TYPE>.png` in a PLATE render is not a single neuron.** All 63 are
  byte-identical to their type-group file, because `04` keys a profile by its trace label, and `50`
  re-measures that equality on every run rather than asserting it. The expansion scenes'
  `front_<TYPE>_<bodyId>.png` (38 of them) ARE one neuron each — but at the same cropped framing, so
  neither kind gives an uncropped source. A true single-neuron frame for FAFB, or an uncropped one
  for any volume, needs a fresh `04`/`12` render.
* **The frames are per-view, not per-atlas.** They describe where these three templates land in these
  renders at this camera. A different viewport, scale or azimuth changes the template bbox and every
  fraction with it — re-measure rather than rescale.
* **Open question, flagged not decided.** `anatomical` truncates `l-LNv` by 52–65 % in every volume. If
  the lateral neurons are meant to be in the plate, `anatomical` needs either a wider half-width or
  the same `l-LNv` exception `population` now carries.

## 10. Applying a scheme to a NAMED neuron — the recipe `52` proves out

`analysis/52_crop_scheme_gallery.py` crops 59 named neurons by four schemes and appends the pages to
`figures/type_mapper-validation-expansion.pptx` (§12). The parts another exporter needs:

```python
im, dev, mesh, skel = M50.ink_masks(path)              # the split from §1
anchor = M50.bbox(mesh)                                # THIS image's own template box
box = M50.from_fraction(FRACTION[volume][scheme], anchor)   # §4's projection
clamp = {"left": max(0, -box[0]), "top": max(0, -box[1]),
         "right": max(0, box[2] - (im.width - 1)), "bottom": max(0, box[3] - (im.height - 1))}
box = [max(0, box[0]), max(0, box[1]), min(im.width - 1, box[2]), min(im.height - 1, box[3])]
# ... and the clamp is PUBLISHED per crop, never absorbed (§8's rule; 46 of the 212 crops clamp)
```

* **The anchor is the portrait's own mesh box**, and on these files it is a pure translation of the
  render's (male-CNS offset −936, −492; BANC −683, −585) — measured exact, not fitted. The projected
  midline lands within **1 px** of each portrait's own mirror fit, against a 6 px noise floor.
* **Which block** comes from `M50.block_of(settled_type)`, the same prefix rule that built the blocks.
  Zero or two hits is a refusal, not a default. Where a neuron settles blank (the DN3 fragments) the
  block is an ASSIGNMENT, and the row says `[borrowed]` — a derived frame and a chosen one must not
  look alike in a figure.
* **Containment is gated on two masks** — the `dev > 90` core the frames were fitted to, and the
  mesh-subtracted arbor — because neither bounds the other (§1). 59/59 pass, after clamping.
* **`mesh` on a portrait reproduces the portrait** (§9), so a page of framings needs four columns to
  show three real differences.

## 11. A GROUP of neurons, in one frame — the aggregate `52` renders

A plate block, a settled letter, a curator's pair: the question a reader asks of those is what the
**frame** does to the group, and that can only be seen with the group's neurons in one image. `52`
draws each group as one scene and lays the 16 groups out as **two pages, one row per group, four
columns for the four framings** (male-CNS's 8 groups and BANC's 8). A single-neuron group is one
layer, so one row shape serves every group and a column compares the same frame across groups.

**A group's key names how its settlement arrived**, because two groups can share a name and an
answer: `BANC · SMP217 (curated, no flow) → s-CPDN3A` (the sixth BANC row, added on the user's
request of 2026-10-10) and male-CNS's `SMP217 → s-CPDN3A` are both six neurons settling one letter,
but the male-CNS six come from `24`'s window rule and the BANC six from a curator's
`custom_annotation` on rows no FAFB flow reaches at all. The gate that keeps the BANC group honest
is that its six are EXACTLY `35`'s `not_mapped` class, checked in both directions.

```python
vs = VisualizeSkeleton(dataset=DATASETS[col], neuron_layers=[[int(b)] for b in members],
                       custom_layer_names=[group_slug(key)] * len(members),  # ONE legend name
                       neuron_colors=[palette[r.settled_type] for r in members],
                       neuron_alpha=0.8, skeleton_mode="tube", brain_mesh="native",
                       brain_mesh_color=rgba(04.BRAIN_MESH_HEX[col], 04.MESH_ALPHA), ...)
export_individuals_from_html(page, granularity="legend", views=["front"], auto_crop=True, ...)
```

* **The members share one legend name, not one colour.** At `granularity='legend'` the exporter
  collapses same-named layers into a single profile while each neuron keeps its own colour — `07`'s
  documented trick, and the reason an aggregate can show a mixed-letter group honestly: `5thsLNv_LNd6`
  drawn as one panel shows `5th-LNv`'s `#ffbb78` and `LNd_CRY+_ITP+`'s `#ff7f0e` as two hues.
* **Colour is the plate's palette, read from the table.** `user_data/clock_neuron_palette.csv` is
  loaded through `04.load_palette()`, which refuses a type with no entry and one colour serving two
  types; `05` refuses to plate a render whose recorded palette sha differs from the file on disk,
  because the pixels carry the palette they were drawn with. The ten DN3 fragments keep
  `22.GROUP_HUE["unmatched_fragments"]` = `#d62728` by the user's instruction — and that value is also
  the palette's `LNd_CRY-`, which is stated here because it means a red panel is ambiguous against the
  plate wherever both appear.
* **Alpha is a render-time property, so it is certified, not asserted.** Every image is checked
  against its own scene's `render_params.json` for `neuron_alpha == 0.8`, the column, the dataset and
  the layer count; an absent or mismatched field refuses. `22`/`45` draw at 0.5 and `04` plates at
  0.6, so a page that states an alpha has to name the render that earned it.
* **The precondition the merge used to measure is now a gate on the render**: the aggregate's mesh box
  must EQUAL the box its members' profiles share (male-CNS 1332×790 at (28,29,1304,761); BANC
  1899×627 at (26,29,1871,598)). If it did not, a row and the aggregate containing it would be cropped
  by different frames — the one thing a row of comparisons may not do.
* **The gates carried over from the rows**: every member's core AND arbor box inside the group's
  projected `population` and `block` crops after clamping; the projected midline within `50.NOISE_PX`
  of the aggregate's own mirror fit (worst 3 px, on the fourteen-neuron `CB4091 → s-CPDN3C` scene);
  one block per group, enforced.
* **An aggregate is named for its GROUP, never for its size.** The first pass merged portraits into
  files named `<vol>__<n members>__<block>`, and male-CNS's two 3-neuron groups are both
  `MCNS__3__block-dorsal`, so the second overwrote the first and two deck pages drew one picture —
  every in-memory gate passed because the gates read the members while the page read the path. The
  slug is the legend name now, and the run still gates that no two groups' crops are byte-identical
  in any column unless their member sets are identical.

## 12. The pages, and the deck they live in

Both page kinds live in `figures/type_mapper-validation-expansion.pptx` (the user, 2026-10-09: A4
like that deck, and its pages added there directly), so the crop vocabulary and the validation
figures a reader already cites are one file: **pages 11-12 are the two group pages, 13-19 the 59
per-neuron rows**, 19 pages and 384 pictures in all. A re-run REPLACES its own pages rather than
stacking a second copy: the new ones are appended first and the old ones dropped after (dropping
first hands python-pptx a partname a live slide still owns), and `05.drop_pages` takes the FIRST
slide matching each title — a replace that rebuilds a page under an identical title otherwise deletes
the NEW page and keeps the OLD one, which is exactly what happened before that rule was written down.
Everything this script does not own is then verified by title, not by index: the ten `22`/`45`
pages' ordered embedded-picture digest lists are identical before and after (84 pictures), their
previews are byte-identical, no title appears twice, and previews beyond the last page are pruned —
`figures/<stem>/<n>.png` is named by position, so a shrinking deck leaves a caption on another page's
image otherwise.

* **Row pages keep the user's group order and never split a group** unless it cannot fit a clean page
  at all, and then it splits EVENLY (14 → 7 + 7). Row height is 18 mm, and that number is a
  measurement: at 20 mm the packer stranded a 2-row page (10/7/7/6/10/**2**/11), because the ten
  fragments cannot share a page with the two singletons before them; at 18 mm the same rules give
  10/7/7/12/6/11 with no sparse page and the crop still 39.6 mm wide, which is what legibility
  actually depends on.
* **Aggregate pages carry four panels in a 2×2 grid** (mesh, population, skeleton, block), sized from
  the deck's own page read back with `Presentation().slide_width`, not from a constant: a layout
  hardcoded to landscape would silently draw a portrait page.
* **A header that will not fit refuses before drawing** (`22.header_fits`), which is how the title
  formula lost its tail: `… — BANC · DN3 fragments (borrowed): 10 neurons, one composite` measured
  85 characters against the ~82 a 12 pt line holds at 186 mm, and the honest fix was to shorten the
  title rather than grow the band past what the page can spare.
* **A probe run writes its own record topic.** `--out-deck` (or `--no-page`) lands its manifest in
  `records/<date>_<producer>-crop-scheme-gallery-probe-run/`, because a date-keyed folder holds ONE
  manifest and the first scratch compose of this pass did overwrite the deliverable run's (§7).

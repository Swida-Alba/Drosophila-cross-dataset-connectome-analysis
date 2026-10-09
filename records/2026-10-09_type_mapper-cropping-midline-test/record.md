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

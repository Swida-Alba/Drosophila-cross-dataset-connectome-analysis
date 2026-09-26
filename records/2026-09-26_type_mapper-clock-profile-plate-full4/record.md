# 2026-09-26 — clock profile plate, revision full4

**What changed from full3:** each dataset's brain outline now carries its own hue
so the three columns are identifiable by their template rather than only by the
header, and the **column order is male-CNS – FAFB – BANC**, putting the reference
volume in the middle between the two it is mapped onto. Groups, crop and page
geometry are unchanged.

**Mesh colours** (as specified, alpha 0.02): male-CNS `#1F77B4`, FAFB `#FF7F0E`,
BANC `#2CA02C`. `brain_mesh_color` takes the alpha embedded — an `rgba()` string or
an `(r, g, b, a)` tuple; there is no separate `brain_mesh_alpha` field — so 04
converts the hex with `rgba()` and records the resolved strings in its run
manifest.

**Scripts:** `04 --skeleton-mode tube --mesh-alpha 0.02 --stamp full4` →
`05 --stamp full4 --single-page`.

## Measured run (04)

| Column | Layers | Neurons | `plot_neurons` | export | cells |
| --- | --- | --- | --- | --- | --- |
| FAFB | 21 | 242 | 123.5 s | 37.0 s | 21/21 |
| MCNS | 21 | 204 | 49.7 s | 35.6 s | 21/21 |
| BANC | 21 | 198 | 210.5 s | 41.2 s | 21/21 |

627 neurons, 63 profiles, **500 s**. Clip gate clean on all 63.

## Proof the parameter actually did something

Before committing to an 8-minute render, one type was rendered across all three
columns and the mesh pixels sampled (near-white pixels whose channel spread is
2–30, i.e. the faint tint rather than the saturated neuron). The dominant tints
come out hue-separated exactly as specified:

| Column | Sampled mesh pixels | Dominant tint | Hue |
| --- | --- | --- | --- |
| MCNS | 11,420 | (246, 249, 251), (237, 243, 247) | blue-dominant |
| FAFB | 11,245 | (254, 249, 245), (253, 244, 236) | red/warm-dominant |
| BANC | 9,917 | (246, 250, 246), (246, 251, 246) | green-dominant |

At 0.02 the outline is a 5–19 level deviation from white — visible as a column
identity, never competing with the neurons. If it reads too faint in print,
`--mesh-alpha 0.05` is the knob.

## Composition

Read back from the saved deck: 1 slide, 210 × 297 mm, **63 pictures** in three
columns whose headers sit left-to-right as male-CNS (89 mm) → FAFB (111 mm) →
BANC (133 mm), 21 rows in the curated order, cells 22.01 mm wide at a 12.81 mm row
with 0.25 mm male-CNS pitch, zero shapes overflowing. Aspects 1.718 / 2.009 /
3.153 — male-CNS remains the tallest, so it still sets the row height.

Inspected as `figures/type_mapper-clock_profile_plate_1.png`: the three columns are
separable by tint at a glance, per-type colours are unchanged from full3 (colour
keys to the type, not the column), and no arbor is cut at a frame edge.

## Addendum — column scaling (compose-only, renders untouched)

Male-CNS is scaled until its height matches FAFB's, BANC is drawn 20% larger than
its own equal-width fit, and the base width is then solved so 21 rows exactly fill
the page. Aspect ratios are preserved throughout: each image's width follows from
its own aspect at the planned height, so nothing is stretched.

| Column | Height | Width | Pitch to next image |
| --- | --- | --- | --- |
| male-CNS | 12.81 mm | 22.01 mm | 0.25 mm |
| FAFB | 12.81 mm | 25.73 mm | 0.25 mm |
| BANC | 9.79 mm | 30.88 mm | 3.27 mm (centred in the 12.81 mm row) |

Read back from the saved deck rather than taken on trust: 1 slide, 63 pictures,
21 rows per column, last row bottom at 287.0 mm of 297, zero overflow. The vertical
space is now minimal by construction — 21 × 12.81 + 20 × 0.25 = 274.0 mm, which is
exactly the usable height between the 13 mm header and the 10 mm footer. No
re-render: `data/raw/skeleton_profiles/type_mapper-full4/` is unchanged, only the
composition moved.

## Superseded

full3's plate record, its 63 renders and its cropped intermediates moved to
`archive/2026-09-26_pre-full4/`; 04's full4 run manifest is archived with them.
The mesh probe render was deleted rather than archived — it was a parameter check,
not a result, and its numbers are recorded above.

## Caveats

`provenance.json` reads `drocat_sha: 85ceaf0` with **`drocat_dirty: true`** (the
head has moved several times today as other work lands), so this stays a working
figure until DROCAT commits and `03→04→05` re-run (~9 min).

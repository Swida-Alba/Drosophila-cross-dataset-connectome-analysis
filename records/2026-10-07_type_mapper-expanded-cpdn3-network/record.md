# 2026-10-07 — the expanded `CB4091` / `SMP217` allocation as a network (`type_mapper-expanded-cpdn3-network`)

**Asked for:** "based on the validated results and corresponding records / indexed files, write an
edge list of the expanded CB4091, SMP217 mapping breakdown like the SMP227, stored and visualized
by the network." Planned first (`_plan/plan-expanded-cpdn3-network.md`), and the three open
decisions came back: **draw the list from `settled_type`, without rivals**; **grade in the hover
only, colour stays dataset-side** (as recommended); **one combined list and figure**.

**Script:** `analysis/42_expanded_cpdn3_network.py` (dry-run, then three applied runs — see
§What the gates caught).
**Backend:** shared with `41`, not copied — `42` imports that script and calls its
`read_style_state` / `render_network` (DROCAT's `vispath_pkg.VisualizePath` headless) /
`gate_payload` / `bake_view_state` (§2.20's `tier_ladders_render.apply_on_load`) / `gate_view`.
**Datasets:** `male-cns:v1.0` and `flywire_FAFB_v783` are read to classify nodes; no mapper call.
**Provenance:** DROCAT `26ac79b`, **`drocat_dirty: true`** — and `vispath.py` is in the dirty set,
so §5 grades this a working figure, exactly as `41`. `24` (the allocation itself) also ran dirty,
which `26`'s own `limits` already say.

## What the figure is

The other side of `MCNS_validated_245.csv` from `SMP227`: the 26 neurons whose `mapper_status` is
`route_added` — reached by **no** FAFB clock flow, so their FAFB letter is `24`'s working
allocation rather than a claim.

| row | male-CNS type | neurons | published letter |
| --- | --- | --- | --- |
| 1 | `CB4091` | 14 | `s-CPDN3C` |
| 2 | `CB4091` | 6 | `s-CPDN3D` |
| 3 | `SMP217` | 6 | `s-CPDN3A` |

**31 nodes / 52 edges** (type→neuron and neuron→letter per row), every weight 1.
`CB4091` is 20 neurons (10 `_L` / 10 `_R`), `SMP217` is 6 (3 / 3). Grades: **ready 12 / hold 14**,
all 14 holds inside `CB4091`; `SMP217` is unanimously ready.

## Saved

| File | Where | Tracked |
| --- | --- | --- |
| the derived edge list (52 rows, 5.6 kB) | `data/clock_validated_expanded/CB4091_SMP217_validated_edgelist.csv` | **yes** — `sha256 c774b2dba1a8…` |
| the view (1.98 MB, offline) | `data/clock_validated_expanded/MCNS_validated_CB4091_SMP217_network.html` | **yes** — `sha256 0dcf961f7fe0…` |
| the working Net-Viz render | `data/raw/network_scenes/plot-network_expanded-cpdn3-cb4091-smp217_20261007_001622/` | no (§3) |
| manifest + provenance + this file | `records/2026-10-07_type_mapper-expanded-cpdn3-network/` | yes |

The list is **derived, not hand-written** (unlike `SMP227`'s, which the user curated and `41`
moved in), so it carries the columns the renderer needs rather than leaving them to be inferred:
`source_group` / `target_group` (so re-importing the CSV into the Net-Viz tab reproduces the
colours), and `edge info` / `source info` / `target info`, which vispath turns into per-edge
`custom_labels` and per-node `dataset_info` — measured in the payload:
`{basis: "24 window rule", grade: "hold"}` on an edge, `{instance: "SMP217_L"}` and
`{FAFB clock type: "yes", settled here: "6"}` on nodes. That is where the grade lives, per the
user's decision: **readable on hover, never a visual channel.**

## Verified (the gates, all re-run against the filed bytes)

* **One set, three files.** The 26 ids are set-equal across `26`'s table rows
  (`mapper_status == 'route_added'`), `23`'s route-population file, and `26`'s manifest
  `graded_rows` keys; the census is `CB4091` 20 / `SMP217` 6, and the letter census is exactly
  14 / 6 / 6.
* **The letter is agreed, three ways.** For every neuron,
  `settled_type == custom_annotation == 25's fafb_type_by_window_rule`. The figure cites all three
  files, so a disagreement would be a contradiction in the article, and the run refuses on one.
* **It is still not a claim.** `fafb_mapped_type` and `match_annotation` are empty on all 26, and
  the table's claim count is re-measured at **204** after the derivation — the derivation cannot
  move it (AGENTS.md §9).
* **§0.** `s-CPDN3A/C/D` re-derived from `flywire_FAFB_v783`'s `circadian_clock` types.
* **The grade identity is measured, not assumed.** `Counter(grades) == {ready: 12, hold: 14}`, and
  the `hold` set is **set-equal** to the manifest's `frames_agree == 'DISAGREE'` set — true today,
  and the gate makes the next reader measure it rather than inherit it.
* **Weights all 1** → link width is schematic; no flow quantity may be read off (`09`/`41`'s caveat).
* **Style imported** from `figures/type_mapper-mapping_graph-20261003_230026-layout-bak.json`,
  the same file and the same keys as `41`: `MCNS #1f77b4` / `FAFB #ff7f0e` @ 0.6, modal 45 × 20
  geometry, uniform `rgb(100,116,139)` @ 0.6 edge base, `round-square` / nodeSize 30 / fontSize 8 /
  arrowSize 4 / `log_e`. Its 103-node positions, spacing and 26 hand-set borders are not taken.
* **Payload (gate 6, `41`'s).** 31 nodes / 52 edges survive the renderer; each node's colour is
  its group's imported hue; one uniform non-circle shape key; edge base `#64748b`; **0 external
  references**, so the view renders offline like the cited `-pptsafe` figure.
* **Browser (gate 7, `41`'s, over the filed bytes).** All 31 nodes at the authored positions
  within 0.5 px, nothing hidden, fills/alpha/shape/size as authored, and the **rendered** box
  61..1259 × 158..683 inside a 1320 × 822 canvas with the fit confirmed to have run; 198 kB PNG
  painted. Inspected as an image at two window heights — the three rows, the two side columns and
  the legend (`FAFB (3)`, `MCNS (28)`, `31 nodes, 52 connections`) all read.
* **Determinism.** The second and third runs reported
  `CB4091_SMP217_validated_edgelist.csv unchanged — the derivation is deterministic`: same 52 rows,
  same bytes, so the list is a function of the published table, not of the run.

## The layout is authored, and the gap was chosen by measurement

`41` authored three bands for six neurons at the template's default 90 px gap. Twenty-six neurons
do not fit that: the widest row is 14, and at 90 px the box is 1415 model px, whose fit into the
reference canvas solves to **zoom 0.72** — an 8 px label drawn at 5.8 px. The gap is therefore
authored at **70 px** (still 25 px of air between two 45 px boxes), which solves to **0.848** and
**6.8 px** effective. The solve is truncated, never rounded up, and a **0.6 floor** refuses the run
rather than shipping unreadable labels. Rows sit 300 px apart, the type name 230 px to the left of
its rows' first neuron, the letter 230 px to the right of the widest row's last.

## What the gates caught (all three were this script's or `41`'s own bugs)

1. **A zoom that rounded up past its own fit.** `round(0.84806, 4) = 0.8481` made
   `box × zoom + 2·margin` exceed 1320 by 0.05 px, and the gate refused a figure that did fit.
   Fixed by truncating the solve and giving the canvas comparison 1 px of tolerance — a gate that
   fires on floating-point noise is the next author's bug, not the figure's.
2. **A figure that opened clipped, with every check green.** The first 42 run passed the size
   arithmetic and the screenshot showed the left column off-canvas: the template's init centres the
   **model origin**, not the authored box, so `pan.x` was 50.5 while the box spans model
   x ∈ [−707.5, 707.5]. The size check could not see a position error. Two fixes: the render now
   bakes a **fit-on-load** step (waits until the state's positions have landed, then
   `cy.resize(); cy.fit(elements, 60)` — the viewer's own Fit action), and `gate_view` now asserts
   the **rendered** bounding box lies inside the canvas. `41`'s 9-node view was re-filed through
   the same path (it happened to be visible before, and now fits at zoom 2.18 instead of sitting
   small at 1.0) — recorded in `records/2026-10-07_type_mapper-smp227-validated-network/`.
3. **`math` imported by a patch that failed silently mid-file.** The manifest-field patch also
   lost `def gate_view(`'s first token; `pyflakes` caught it as an unmatched parenthesis before
   anything ran.

## Caveats to carry into any caption

* These 26 letters are `24`'s **allocation**, not mapping claims; male-CNS claims stay 204, and the
  figure must not be captioned as if the mapping reached them.
* Every weight is 1 → width is schematic.
* Colour is dataset side, so `CB4091`/`SMP217` and their 26 neurons share the male-CNS blue; the
  rows and the labels carry the distinction.
* 14 of the 26 are graded `hold`, and for exactly those 14 the male-CNS-internal frame points to a
  different letter (D 15 / A 6 / B 5) — **deliberately not drawn** on the user's instruction; the
  disagreement is in `26`'s manifest and in the hover word.
* ~~Working figure: DROCAT dirty at run time, including `vispath.py`.~~ **Lifted the same
  day:** re-run on `9382ed8`, then again on `f1ebc7e` (both clean, `drocat_dirty: false`), view now
  `sha256 c21f1afdd6e6…`, and the derived list byte-identical through five runs
  (`c774b2dba1a8…`) — quotable. The versioned copies drawn from it are in
  `records/2026-10-07_type_mapper-rerender-network-views/`.

## Follow-up (2026-10-07): the view is filed under a versioned name

The deliverable cited above as `MCNS_validated_CB4091_SMP217_network.html` is now
`MCNS_validated_CB4091_SMP217_network-20261007_173315.html` (live, quotable), with its layout backup
beside it; the plain-named file is at
`archive/2026-10-07_superseded/224622/data/clock_validated_expanded/`. `42` files through `41`'s
`versioned_name()` / `archive_prior_generations()` now, so a re-run replaces its generation instead of
leaving a plain-named twin beside it. The derivation is untouched: the same 52 edges over 31 nodes from
`settled_type`, byte-identical across the runs this record already counts.

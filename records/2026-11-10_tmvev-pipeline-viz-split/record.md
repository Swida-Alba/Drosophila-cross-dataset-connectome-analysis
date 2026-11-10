# TM VEV pipeline visualization — generation 04: validation and expansion separated

**Date:** 2026-11-10
**Question:** The user supplied a new edge list
(`~/Downloads/edge_list_20261110_144922.csv`, 11 nodes / 10 edges) that
**separates validation from expansion**, with expansion becoming a
**standalone finding** rather than a branch off the validation lane (the
generation-03 coupling). Render it as a new visualization in a **separate
directory**, following the saved 4-lanes layout style
(`~/Downloads/TMVEV_pipeline_viz-layout-4-lanes.json`, the user's 2026-10-10
viewer export of generation 03).

**Scripts run (this repo, not `analysis/`):**
`data/TMVEV_pipeline_viz_split/04_validation_expansion_split_render.py`.
Like the series' render scripts, these live beside their deliverables at the
user's instruction and re-derive nothing from data, so they take no §7 row;
the family index is `ARTIFACT_INDEX.md` §2.18 (a generation-04 row added).

**Inputs:** the user's two Downloads files, copied verbatim into the new
folder as `04_validation_expansion_split_edgelist.csv` (keeps its
`source,target,weight` header, uniform `weight=1`) and
`reference-layout-4-lanes.json` (the style source only). No dataset, no cache,
no connectome read.

**Outputs:** `data/TMVEV_pipeline_viz_split/` — the edge list, a self-contained
render script, a constructed-in-style layout seed
(`04_validation_expansion_split-layout.json`), the interactive HTML, a README,
and a headless verification capture
(`verify_gen04_validation_expansion_split.png`). Per-file SHA-256 in
`run_manifest.json`.

**Renderer:** `comparison.mapping_visualization._vispath_html` →
`VisualizePath._plot_cytoscape_network`, layout `dagre` (LR),
`node_shape='round-square'`, four color-lane legend groups, uniform weight
(never a flow quantity). The layout is baked through the shared
`apply_on_load` helper **imported** from
`data/clock_native_and_mapper/tier_ladders_render.py` (§2.20), not copied.

## Main results

**The split topology (11 nodes / 10 edges), two independent flows:**

    VALIDATION (black-bordered, solid black edges) — bottom row:
        Type mapping → Connectivity verification → Morphology qualification
                     → Validated homologs

    EXPANSION — standalone finding (red-bordered, dashed red edges):
        Source neurons → Connectivity homolog finding ─┐  (fork, top)
                       → Morphology homolog finding ───┤  (fork, joins)
                                                       └→ Candidates
                       → Reciprocal comparison → Mutual best → Expanded homologs

The two finales are deliberately distinct: **Validated homologs** = verified
mapper claims (the validation lane's output); **Expanded homologs** = de novo
findings from the source neurons via the two-branch finding + reciprocal
mutual-best rule (the expansion finding's output). Nothing in the expansion
lane reads the type mapping; nothing in the validation lane reads the
expansion finding. Node hovers ground each name in the pipeline's stage
vocabulary (resolve_type_pairs / bodyId scan / morph_qualified v3 / expansion
categories / stage 5d backward / union window) and cite the published
populations with their record rather than asserting them as this figure's own.

**The layout is a constructed-in-style seed, not a viewer export.** The
reference export's 9-node set no longer matches this 11-node topology, so the
render's `layout_state` gate would (correctly) refuse it. The seed extends the
saved 4-lanes grid: x pitch 120, row pitch 80; the expansion fork straddles the
middle row symmetrically (connectivity finding y≈11, morphology finding y≈91,
the chain y≈51); the validation lane is the bottom row (y≈171), as in the
reference. Role colors at 0.2 opacity (orange source/mapping, teal
connectivity, blue morphology, green finale); 90×40 nodes; validation
black/solid vs expansion red (`rgb(140,0,0)` border, `#8c0000` dashed edge);
flow routing. The gate passes on the seed (11 positions both ways, legacy
`layout` agrees, 10 `edgeStyles` in element order).

**Framing verified in a real browser.** Headless Chrome over CDP
(`tests/vispath/heatmap_cdp.py` `Page`) at a 1600×900 window (real canvas
1320×681): an initial `cy.fit()` to the *full* canvas put the validation row
below the fold once the ribbon is visible, so the baked transform was tuned to
the *visible* region — final `zoom 1.55, pan (134.4, 29)` shows both lanes
fully above the fold with the validation labels clear of the template's
bottom-left help hint. Baked-on-load state re-measured equal to the seed
(11 nodes / 10 edges), **0 page errors**. Capture kept as
`verify_gen04_validation_expansion_split.png`.

## Decisions

- **Separate directory.** `data/TMVEV_pipeline_viz_split/` (sibling of the
  series folder), per the user's "in a separate dir"; the series keeps
  generations 01–03. Generation numbered 04 to continue the lineage.
- **Edge list kept verbatim**, including its `weight` column (all 1) — a
  deliberate deviation from the series' `source,target,kind` convention so the
  figure stays traceable to the user's file; the weight is inert.
- **Expansion on top, validation on bottom**, matching the reference 4-lanes
  arrangement (expansion was the top row there). Reversible by re-export.
- **Constructed seed, disclosed as such** in the folder README and the JSON
  metadata; a fresh viewer export can be baked over it with `--layout`.
- **Working figure, not quotable.** Rendered on DROCAT `14b0800e` with a
  **dirty** vispath tree (`vispath-subproject/src/vispath_pkg/vispath.py`
  modified — on the render import path), so the HTML ties to no clean commit
  (`provenance.json` `drocat_dirty: true`). Re-render after DROCAT is committed
  to make it quotable. Edge hovers are declared in the render script but do not
  reach the HTML (the vendored template does not wire edge titles to tooltips —
  the series README's measured caveat), so the edge basis lives in the script.

## Regeneration (2026-11-10, later) — backend update

The user reported the DROCAT backend updated and asked for the HTML
regenerated. Re-rendered on DROCAT `c8374433` ("fix(vispath): use single line
spacing in PowerPoint labels", one commit past the original `14b0800e`). The
working tree is **still dirty** (same vispath.py / test modifications), so the
figure remains a working figure, not quotable. The layout seed is unchanged
(gate passes, same sha `97cd071bedd6…`); the regenerated HTML is
2,541,848 bytes / sha `fa954a1fc94b…`. Re-verified headless: baked-on-load
`zoom 1.55 / pan (134.4, 29)`, 11 nodes / 10 edges, **0 page errors**, and the
refreshed capture is **pixel-identical** to the original (same sha
`b872fb85e435…`) — the backend's PPTX label-spacing change is a visual no-op
for the network canvas. `provenance.json` and `run_manifest.json` updated to
this render.

## Layout import (2026-11-10, later) — the user's saved vertical arrangement

The user arranged the figure in the viewer, saved a portable HTML
(`~/Downloads/04_validation_expansion_split_20261110_160842.html`), and asked
for that saved layout to be applied — first to the saved file itself, then to
the canonical `04_validation_expansion_split.html`. The arrangement was
imported from the save's `#vispath-portable-state` bundle into
`04_validation_expansion_split-layout.json` (replacing the constructed
horizontal seed): **two vertical columns** (validation left x≈202, expansion
right x≈515 with a horizontal fork), 90° rotation, 80×40 nodes, expansion
edges red **solid** (the save changed them from dashed), same four lane
colors. Positions and per-node/per-edge styles preserved exactly; only
zoom/pan re-fit. The render's gate passes (11 positions both ways, legacy map
agrees, 10 edgeStyles). Re-rendered and re-verified headless at 1600×900: the
tall default ribbon leaves ~368 px visible, so the fit is
`zoom 0.8335 / pan (330.9, 79.3)`, whole figure above the fold, 0 page errors;
capture refreshed. This supersedes the seed/framing described under Main
results. `reference-layout-4-lanes.json` remains beside as the historical
style source only.

## Next steps

- If adopted article-facing, re-check the hovers against the pipeline
  docstring and re-render on a clean then-current head.
- The user may re-arrange in the viewer and export a fresh state; bake it with
  `--layout <path>` (the gate accepts a matching export).
# banc213: deck pages 5 and 6 — the plate and the population page on BANC's own 213-neuron annotation

**Date** 2026-10-03 · **Script** `analysis/21_banc_full_clock_pages.py --stamp banc213` (new; no existing
script was edited) · **Datasets** `banc_v888` (the new renders and the native annotation),
`flywire_FAFB_v783` (the 21 row names), male-CNS and FAFB pixels inherited from `full5` / `pop2`

## Question

Pages 1 and 2 draw BANC's column from what the FAFB mapping *claims* (198 neurons). What do the same two
pages look like with BANC drawn on **its own clock annotation** — 213 neurons — while male-CNS (204
claims) and FAFB (242, §0) stay the identical pixels?

## Generation source of the set on the page

`16`'s one-row-per-neuron table is the page's membership, and `16` refuses to write unless `03`'s claims,
`10`'s nine A−B neurons and `08`'s (A ∪ C) − B reproduce neuron for neuron. The three 213s were proved to
be one set before any pixel was drawn:

```
14's banc_clock_annotated.csv 213  vs  16's BANC_native_and_mapper.csv 213   symdiff 0
08's A ∪ C = 162 ∪ 133 = 213       vs  both                                 symdiff 0
03's claim union 198 ⊆ 213, extra = 15 (7 evidence_reached + 2 pooled + 6 not_mapped)
```

Every one of the 213 lands on exactly one §0 row (`custom_annotation` wins, else `fafb_mapped_type`;
0 composite values in the column, 0 unassigned, 0 empty rows, 0 types outside §0). The 6 `not_mapped` are
`SMP217`, hand-assigned to `s-CPDN3A` by `user_data/banc_mapped_type_annotations.csv`, whose own rows say
that assignment carries **no mapper evidence** and enters **no claim set** — the page's note says so too.

| FAFB row | page 1 (claims) | page 5 (annotation) | | FAFB row | page 1 | page 5 |
| --- | --- | --- | --- | --- | --- | --- |
| APDN3 | 7 | **12** `*` | | s-CPDN3C | 20 | **22** `*` |
| l-LNv | 5 | **6** `*` | | s-CPDN3D | 39 | **40** `*` |
| s-CPDN3A | 30 | **36** `*` | | 16 other rows | — | unchanged |

## Parameters

- Renders: tube mode, viewport 1600×900 at scale 2, `brain_mesh='native'`, `vnc_mesh=False`,
  `mesh_roi=[]`, mesh alpha **0.02**, neuron alpha **0.6** for the 21-layer column and **0.2** for the
  one-legend overlay (07's reasoning: 213 arbors share one frame). Colours from
  `user_data/clock_neuron_palette.csv`, SHA-1 `952debb9…` — the same table `full5`'s
  `render_params.json` names, checked before plating so page 5 cannot show hues page 1 does not.
- Cells resampled to 1400 px, which is `full5`'s own `cell_size_px`, read out of its manifest.
- Cost: BANC column **269.3 s** (21 layers, 213 neurons; `full5`'s 198-neuron column was 234.2 s), BANC
  overlay **245.1 s** (`pop2`'s 198-neuron panel was 189.0 s). FAFB and male-CNS cost nothing: 42 crops
  and 2 panels were reused. Those two timings come from the run log, not from `run_manifest.json` — the
  stages were reused on the compose that shipped, and the manifest says
  `{"seconds": null, "rendered_this_run": false}` rather than a flattering 0.0. `render_params.json` now
  carries `column_seconds`/`overlay_seconds`/`rendered_at_drocat` for every future render.

## Result

`figures/type_mapper-clock_profile_plate.pptx` is **6 pages**: page 5 (63 pictures, 21 rows), page 6
(3 panels). `shapes_overflowing_page = []`, `08.check_deck` clean (no shared slide parts, every page
titled), and pages 1–4's embedded picture digests are **identical to git HEAD**, verified a second time
outside the script.

- **Scale gate: max delta 0.004 mm vs page 1** — F 25.734, row 12.81, pitch 0.25, top band 13.0, gutter
  34.0, margin 46.685, block 116.63 mm, aspects MCNS 1.718 / FAFB 2.009 / BANC 3.153. Page 6 copies page
  5's measured column boxes, so the new pair reads at the old pair's millimetres.
- **The reuse is byte-level, and so is the change.** The 213 crop box came out `[615, 1181, 713, 2551]` —
  *identical to `full5`'s BANC box* — so 16 of the 21 BANC cells re-drew to the byte against page 1 and
  exactly the 5 changed rows differ. Measured on the pixel diff (threshold 12): APDN3 7510 px, l-LNv
  7085, s-CPDN3A 3131, s-CPDN3C 1087, s-CPDN3D 263, and the DN1pA control **0**. The male-CNS/FAFB cells
  and panels hash-match `full5`/`pop2` (42 and 2 of 2).
- Panel framing: `outline_bbox` delta `[0, 0, 0, 0]` px against a page-5 BANC cell, `check_clipped` empty
  — the 213 content fits the box the 198 set defined.

## Three defects, all caught before shipping

1. **A plate page's row gutter must be found by what it says, not by its geometry.** The first reader
   selected text boxes 8 mm tall and >20 mm wide; page 1's *header* box is exactly 8.00 × 116.62 mm, so
   the gutter measured 116.62 mm, `LABEL_MM_GLOBAL` inherited it, F solved to 21.397 mm, and the scale
   gate failed with margin_x 12.0 — a layout crisis that was really a mis-read box. `label_boxes()` now
   matches the first paragraph against the 21 type names and refuses if a row has no gutter.
2. **A gate that assumed "new render ⇒ every pixel changed" failed on 16 legitimate cells.** The deck was
   already saved with both pages when it fired. The corrected gate asserts the exact split — a BANC cell
   equals page 1's *iff* its row's membership is unchanged — which is a stronger check than the one it
   replaced and is what surfaced the finding that the camera is content-independent here.
3. **Preview captions overprinted each other**: one long `"label  counts"` line ran past the 22 mm
   male-CNS box into FAFB's caption. Only visible on the canvas (the deck's own boxes wrap), which is why
   the canvas gets looked at. Now two centred lines, each measured with `textlength` against its column.

## Decisions

- **No existing script was touched.** `21` imports `04`'s constants, `05`'s crop/layout/gates, `07`'s
  outline reader and `08`'s `own_slide`/`check_deck`, and re-expresses only `05`'s per-row placement loop;
  the 0.01 mm gate against page 1 is what keeps that loop from drifting.
- The 5 changed rows are marked `*` in their gutter, with the key and the per-row numbers in the note, so
  the mixture of bases (claims + pool-reached + hand) is on the page rather than in a footnote elsewhere.
- Page titles start `BANC's …`, deliberately not with page 1's or page 2's first lines: `07`'s append
  guard is `startswith`, so a page beginning "Clock population, all 21 types overlaid" would block a
  future `05 → 07` chain.
- Deck order after any `05` run is now `05 → 07 → 08 → 13 → 21`.

## Next

- **Not quotable** (§5): `provenance.json` records DROCAT `c50233e`, `drocat_dirty: true`. The compose ran
  there; the two render stages ran earlier the same evening, bounded by DROCAT's own commit times
  (`bda285c` 16:27:37 → `c50233e` 17:29:37, with the column drawing at 17:03–17:07 and the overlay at
  ~17:34–17:38), so the pixels are not certified against one tree. A clean-head
  `21 --stamp banc213 --force-render` re-grades both pages without changing what they assert.
- If the 2 × 2 grid's `full` cells re-baseline BANC's claims (the open question in
  `_plan/plan-tmvev-family-curated-banc-full-mcns.md`), `16`'s table moves, and with it this page's
  198 + 15 split — `21` recomputes it, so the fix is a re-run, not an edit.
- A male-CNS counterpart is *not* available on the same logic: male-CNS carries no clock annotation in
  any index column, so its "own basis" would be the 219 pool union, a different kind of claim (§9).

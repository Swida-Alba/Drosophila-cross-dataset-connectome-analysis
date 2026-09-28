# 2026-09-29 — the 14 route-only BANC skeletons, rendered

**Asked for:** visualize the 14 BANC neurons that the FAFB-clock → male-CNS → BANC composition
reaches and the direct FAFB → BANC route does not.

**Script:** `analysis/12_route_lookalike_scene.py` (`--mode per-neuron --views front,left,top`).
It recomputes the difference from the committed exports and refuses to render unless it is exactly
those 14 and none of them carries BANC's `circadian_neuron` class — measured again in this run:
route population **245**, transitive BANC **79**, direct pool **207**, difference **14**, classes
`None 8 · amacrine_medulla 3 · lobula_columnar 3`, `circadian_neuron 0`.

## What was rendered

| Path | What it is |
| --- | --- |
| `data/raw/skeleton_profiles/type_mapper-lookalike3/BANC/plot-3d_BANC_CB1393-…_etc12_20260929_024031/` | the scene: 14 layers (one per neuron), colour keyed to BANC type, `banc_v888`, tube mode, brain outline at alpha 0.02, synapses off |
| `…/individual_profiles/{front,left,top}_<type>_<bodyId>.png` | **42** per-neuron profiles (14 × 3 views) |
| `data/processed/type_mapper-lookalike_sheet-lookalike3.png` | contact sheet, whole brain in every cell — shows *where* each arbor sits |
| `data/processed/type_mapper-lookalike_sheet-lookalike3-tight.png` | contact sheet cropped to each neuron's own pixels (small arbors magnified) |
| `type_mapper-lookalike2/BANC/plot-3d_…` | the earlier 8-layer by-type scene (`--mode by-type`), kept as the same-type overlay view |

`records/…/lookalikes.csv` is the per-neuron evidence row (BANC type/Class/region, which lane
matched it, the MCNS type that pulled it in); `render_extent.csv` is the measurement below.

## What they look like

Three readings came out of the render, and the first two were **not** visible in the numbers alone:

1. **The medulla amacrines are real, dense, and unmistakably not clock.** `aMe24`
   (`720575941509451614`, 16,013 skeleton px, 789×325) and `aMe15` (6,766 px, 846×276) fill the
   medulla with a wide, flat, meshwork arbour; `aMe24`'s second neuron is 8,998 px. These are
   `amacrine_medulla` by annotation and look like it.
2. **5 of the 14 cannot be assessed at all — they are stubs, not sparse neurons.** Cropped extent
   ≤ 146 px in *every* one of the three cameras: `CB1393` (84×76, 556 px, `proofread False`,
   0 connections), `LC12 720575941505442498` (117×95, 440 px, `proofread False`, 0 connections),
   `LC17` (72×59, 556 px, **status `TOO_SMALL`**, 0 connections), `LC12 720575941646288584`
   (89×74, 372 px, 3 connections) and `Unknown 720575941440890847` (146×100, 1,663 px). In the
   tight sheet they are a soma ball with one short process — magnification, not sparseness.
   **Three of the five are unproofread**, so their absence of an arbor is a reconstruction fact.
3. **The rest are long-traverse, fine-clawed neurons** — `SMP217` ×3 (3,129–4,163 px), `SLP290`
   (2,079 px), `Unknown` ×2 — a single long process with a small terminal, which is not the shape of
   an s-LNv/l-LNv clock cell.

So the render supports the plan's §2 reading with one correction: the route-only set is not just
"non-clock", it is **partly unassessable** — 3 of its 14 members have no arbor to compare because
BANC never finished reconstructing them.

## Two defects this run caught in itself

- **`granularity='body'` is not a per-neuron switch.** The first attempt exported one image per
  *layer* — 8 PNGs for 14 neurons, because a layer is a single trace. The script's own gate
  (`exported < want`) stopped it; per-neuron means per-**layer**.
- **The mesh defeats a naive crop.** Cropping at grey < 236 caught the 0.02-alpha brain outline, so
  every "tight" cell came out whole-brain sized and the sheet was 14,105 px tall. The skeleton line
  sits at 80–200 grey and the mesh at 241–255, so the cut is 200, and cells are fitted to a box
  (stubs magnified) rather than forced to a width.

## Provenance and status

`provenance.json`: DROCAT `c4e96f4`/`v4.5.0`, **dirty** — but the 14 ids, their classes and their
proofread flags were re-read from the committed `banc_v888` index in this run, and the render used
DROCAT's own `VisualizeSkeleton` with 9 skeletons fetched from the public BANC bucket (5 already
cached). Treat the *scene* as working evidence of what these neurons look like; treat the counts in
`_plan/plan-mcns-clock-route-to-banc.md` §2 as the citable part.

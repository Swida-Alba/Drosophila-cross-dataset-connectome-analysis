# 2026-11-20 — PRW-purple variant pages for the expansion deck

## Question

Pages 1-2 of `figures/type_mapper-clock-upstream-expansion.pptx`
highlight GNG in purple, but the postsynaptic sites just dorsal
to GNG sit in the prow (PRW) and flange (FLA), not GNG
(analysis/308; MCNS PENP = PRW + FLA). Add variant pages with
the PRW mesh purple instead of GNG.

## Run

- Script: `analysis/317_expansion_prw_images.py` (reuses 313's
  site machinery; `mesh_roi=['PRW']`, purple
  `rgba(148,103,189,0.08)`).
- Datasets: `flywire_FAFB_v783`, `male-cns_v1_0`.
- 12 images `{vol}_{key}_{state}_prw.png` (2 types × 3 states ×
  2 volumes); the existing GNG images are not re-rendered.
- Deck assembled by `analysis/314_expansion_deck.py` (now 5
  slides: 1-2 GNG, 3-4 PRW purple, 5 MeVPMe12).

## Main results

Site counts identical to 308/313 (same sites, different mesh):
PRW041 MCNS 2,128/2,377, FAFB 2,365/1,138; SMP582 MCNS
1,520/2,537, FAFB 1,657/1,213. The PRW mesh sits immediately
dorsal to GNG (MCNS post sites ~2 µm from the GNG surface).
Verified in the rendered scenes: `mesh_roi=['PRW']` (3,862
purple px, a narrow dorsal band) vs the GNG scene's 27,986 px
ring; deck page 3 preview shows the purple prow wedge and the
"PRW mesh" legend.

## Gates

- 12 PRW images; per-type pre/post counts equal 308.
- Deck: 5 slides, picture counts 6/6/6/6/4, every embedded
  picture hash matches its source.
- GNG images byte-identical (figure_index slides 1-2 hashes
  929b2662e3 / 4a76ba998e / b12f39779e / cbc8c392b0 preserved).
- No BANC row.
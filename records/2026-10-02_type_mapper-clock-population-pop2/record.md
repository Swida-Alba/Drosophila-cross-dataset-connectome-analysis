# pop2: the 21-type overlay page on the curated palette

**Date** 2026-10-02 · **Script** `analysis/07_clock_population_panels.py --stamp pop2`
**Datasets** `male-cns:v1.0`, `flywire_FAFB_v783`, `banc_v888`

## Question

Page 2 re-rendered so its per-type colours come from the same curated table as page 1 — `07` calls
`04.load_palette`, so the two pages cannot drift apart.

## Parameters and result

`neuron_alpha 0.2`, viewport `1600x900`, one shared layer name and
`granularity='legend'` so all 21 layers collapse into one profile per volume while each neuron
keeps its colour. Renders: MCNS 56.6 s (204 neurons), FAFB 130.2 s (242 neurons), BANC 189.0 s (198 neurons). `07` printed `overflowing shapes: 0` on a 2-page deck.

The framing claim is measurable rather than asserted: `crop_bounds` are MCNS `[522, 1252, 965,
2237]`, FAFB `[558, 1217, 931, 2278]`, BANC `[615, 1181, 713, 2551]` — identical to the boxes `05`
used for page 1 — and the
three panels sit at exactly page 1's cell scale (22.00 × 12.81, 25.73 × 12.81, 30.88 × 9.79 mm), at the
same widths and tops as the superseded `pop1` page. The small centred block is the design ("1 mm
here is 1 mm there"), not a regression.

## Next

Supersede `population-pop1` and its record into `archive/2026-10-02_pre-pop2/`.

DROCAT `76777ad` at write time, `drocat_dirty: True` — per `AGENTS.md` §5 a dirty tree is a
working figure, not a quotable one. The chain also spanned a head move: stage 04 *started* on
`9004dda` (measured in the run log at 16:12:26) and every record was written after it reached
`76777ad`, so provenance names one tree while page 1's pixels may span two. `statvis`, which
`visualize_skeleton` imports at module level, was among the files dirty mid-chain.

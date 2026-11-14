# 2026-11-11 — the crop-scheme gallery rebuilt with the CB2989 ink override (banc03 deck)

## Question

The user (2026-11-10): the retyped CB2989 (`720575941473335616`, native `s-CPDN3E`, settled
`s-CPDN3A`) "is not discriminative" in s-CPDN3A's palette green (`#98df8a`) on BANC's green mesh
— measured, CIE76 dE 32.5 from the mesh wash. Use a darker, non-green ink for that one neuron.

## What changed

- `analysis/52_crop_scheme_gallery.py` gained `NEURON_HUE_OVERRIDE` (`#8e24aa`, `219`'s deck
  purple: L* 37.7 — dark enough for `50`'s `dev > 90` ink classifier — and ≥ 46.5 CIE76 dE from
  every hue it shares a page with, past the `OVERRIDE_DE_FLOOR` 25 gate that refuses a near
  neighbour), consulted first in `hue_of`; and `--reuse-stamp NAME`, which reuses every scene of
  NAME's stamp that carries no overridden neuron and re-renders the rest (`render_all`'s inner
  halves extracted into `fresh_portraits` / `fresh_aggregate` so both render paths share them).
  A hue is a render-time property, so the affected scenes are re-RENDERED, never recoloured.
- Mixed render from stamp `20261029_010500`: reused 16 scene sets (MCNS portraits, 15
  aggregates), re-rendered 2 (the BANC portraits scene — one scene holds all 24 BANC neurons —
  and the `BANC · retyped → s-CPDN3A (1)` aggregate, now `#8e24aa`). The merged render index
  lives under stamp `20261110_ink8e24aa`.
- BANC's other s-CPDN3A-settled neurons (the SMP217 group) keep the palette green: the override
  is by bodyId for the one neuron it names.

## Runs (this folder holds three manifests; `preserve_prior_manifest` kept the earlier two)

1. `run_manifest-20261110_ink8e24aa.json` — scratch `--out-deck` validation into `/tmp`.
2. `run_manifest-20261110_ink8e24aa-2.json` — scratch recompose after fixes.
3. `run_manifest.json` — **the deliverable run** against
   `figures/type_mapper-validation-expansion_banc03.pptx` (post-run sha `44644df3a4551027…`).
   Its `run_kind` says PROBE because `52` keys that wording on `--out-deck` being set — the
   banc03 deck is reached only through `--out-deck`, so the wording is the scratch assumption,
   not this run's fact. The pre-run deck + all 20 previews were archived first at
   `archive/2026-11-11_banc03-deck-before-ink-override/figures/`.

## Gates (measured)

- 60 rows / 16 groups; worst midline drift 2 px (floor 6); 46 crops clamped — identical to the
  2026-10-29 run's numbers.
- Deck 20 pages, this script's 9 replaced, 304 pictures, geometry clean; pages 1–10 and 13 (the
  excluded-neuron page) are foreign and byte-identical (picture digests).
- The rebuild relocates the foreign excluded page to position 11 — repaired by `246`'s relocate
  mode (see `records/2026-11-11_type_mapper-excluded-nonclock-crop-page-banc03/`); final deck
  sha `fa06ebea4d67d064…`.

## Mis-target note

The first live attempt ran without `--out-deck` and rebuilt the WRONG deck (the original
`type_mapper-validation-expansion.pptx`); it was reverted byte-exactly from the archive/HEAD and
is documented in `records/2026-11-11_type_mapper-crop-scheme-gallery/record.md`.

## Reproduction

```bash
python analysis/52_crop_scheme_gallery.py --stamp 20261110_ink8e24aa --skip-render \
  --consensus-src BANC=data/raw/skeleton_profiles/type_mapper-full5-banc03/BANC \
  --out-deck figures/type_mapper-validation-expansion_banc03.pptx
python analysis/246_excluded_nonclock_crop_page.py --stamp 20261110_215200   # relocate repair
```

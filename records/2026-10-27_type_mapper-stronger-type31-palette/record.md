# 2026-10-27 — stronger type31 palette for the DN3 deck

## Question

The APDN3 rows in the DN3 crop deck read as faint/faded: APDN3a and APDN3b
were literal grays in the tab20-derived palette, and several other types used
pastel entries. Strengthen the palette and refresh the renders that use it.

## Method

`164_strengthen_type31_palette.py` archived the old
`data/clock_validated_31types/type31_palette.csv` under
`archive/2026-10-27_faded-type31-palette/` and wrote the new palette:

- chromatic types: raise HSV/HLS saturation to at least 0.55 and cap lightness
  at 0.70, preserving hue;
- APDN3a `#B2182B`, APDN3b `#D01C8B`, APDN3c `#F46D43`, APDN3d `#762A83`
  (explicit strong colours replacing gray/gray/olive/light olive);
- s-CPDN3a2 `#1F8A9E` and s-CPDN3d2 `#4F7A1A` (explicit strong cyan/green
  replacing their still-faint post-boost colours);
- 31 unique types and colours; minimum pairwise CIEDE2000 6.76
  (`DN1pE` vs `DN2`).

`146_clock_31types_scenes.py` now renders the 31-type scenes with
`neuron_alpha=0.85` (was 0.6) and the new palette. Then:

- `146` rerendered MCNS, FAFB and BANC scenes and front profiles;
- `147` rebuilt the 14-page clock profile plate deck;
- `149`/`150` rebuilt the 3-page DN3 subtype crop deck from the new profiles.

## Result

New palette: 514 B, sha256 `3cf41dead78b…`.

31-type scenes (neuron alpha 0.85):

| dataset | bytes | sha256 |
|---|---:|---|
| MCNS | 21,332,278 | `2b7278a090e2…` |
| FAFB | 21,319,036 | `c007c1321d1d…` |
| BANC | 42,190,883 | `3bbe09873317…` |

Plate deck: 87,209,954 B, sha256 `13a88f640da7…`, 14 pages.

DN3 crop deck: 19,893,805 B, sha256 `797f725e6679…`, 3 pages × 48 pictures;
previews `1.png` 1,001,547 B, `2.png` 1,414,566 B, `3.png` 951,003 B.
APDN3a–d are now red, magenta, orange and purple; s-CPDN3a2 is deep cyan and
s-CPDN3d2 is dark green instead of their pale versions.

## Gates — all green

- 31 unique type labels and 31 unique hex colours; minimum ΔE 6.76.
- APDN3a–d and s-CPDN3a2/d2 match the explicit strong colours.
- All three scenes have 31 layers and 31 front profiles.
- Plate deck 14 pages; crop deck 3 pages, 48 pictures each, 16 type labels.
- No data text on the crop pages; block hashes preserved while appending.
- Old palette archived, nothing deleted.

## Caveats

- Chromatic colours were saturation-boosted and their lightness capped, so
  several hue associations changed slightly; APDN3a–d and s-CPDN3a2/d2 are
  new explicit colours.
- The scenes, plate deck and crop deck are the only consumers rerendered here;
  the 31-type heatmaps use their own ramps and are unchanged. `166` later added
  a counts page, so the crop deck is now 4 pages.
- The deck was open in PowerPoint during the render (lock file present);
  close/reopen it to view the stronger colours.

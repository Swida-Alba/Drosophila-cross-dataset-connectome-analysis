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
- 31 unique types and colours; minimum pairwise CIEDE2000 4.82
  (`s-CPDN3d1` vs `s-CPDN3d2`).

`146_clock_31types_scenes.py` now renders the 31-type scenes with
`neuron_alpha=0.85` (was 0.6) and the new palette. Then:

- `146` rerendered MCNS, FAFB and BANC scenes and front profiles;
- `147` rebuilt the 14-page clock profile plate deck;
- `149`/`150` rebuilt the 3-page DN3 subtype crop deck from the new profiles.

## Result

New palette: 514 B, sha256 `0af2ae50f78b…`.

31-type scenes (neuron alpha 0.85):

| dataset | bytes | sha256 |
|---|---:|---|
| MCNS | 21,332,306 | `8f81f25a6a97…` |
| FAFB | 21,319,063 | `96319517b6e6…` |
| BANC | 42,190,891 | `bfc46c0efca6…` |

Plate deck: 87,211,485 B, sha256 `66300f923a75…`, 14 pages.

DN3 crop deck: 19,897,670 B, sha256 `d839a5863fdf…`, 3 pages × 48 pictures;
previews `1.png` 996,693 B, `2.png` 1,405,992 B, `3.png` 946,668 B. APDN3a–d
are now red, magenta, orange and purple instead of gray/olive.

## Gates — all green

- 31 unique type labels and 31 unique hex colours; minimum ΔE 4.82.
- APDN3a–d match the explicit strong colours.
- All three scenes have 31 layers and 31 front profiles.
- Plate deck 14 pages; crop deck 3 pages, 48 pictures each, 16 type labels.
- No data text on the crop pages; block hashes preserved while appending.
- Old palette archived, nothing deleted.

## Caveats

- Chromatic colours were saturation-boosted and their lightness capped, so
  several hue associations changed slightly; APDN3a–d are new explicit colours.
- The scenes, plate deck and crop deck are the only consumers rerendered here;
  the 31-type heatmaps use their own ramps and are unchanged.
- The deck was open in PowerPoint during the render (lock file present);
  close/reopen it to view the stronger colours.

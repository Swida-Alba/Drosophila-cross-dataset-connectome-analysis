# 2026-11-18 — page 8's BANC portrait re-drawn at the 207 mapped neurons (213 − SMP217)

## Question

Page 8 of `figures/type_mapper-clock_profile_plate_banc03_32types.pptx` grids nine
population snapshots in three rows. Its second row was **Each volume's roster**:
male-CNS 219, FAFB 242, BANC **213** — BANC's whole native annotation
(`Class == circadian_neuron` 162 ∪ `Sub Class == DN3` 133). Six of those 213 neurons
are `type == SMP217` with `mapper_status == not_mapped`: they sit in the annotation
landscape but carry no mapper evidence. What does the row's BANC portrait look like on
the **207 mapped** neurons — the 213 minus those six — and what do the row's label and
counts become?

## Scope

- `figures/type_mapper-clock_profile_plate_banc03_32types.pptx` — **page 8 only**.
  Its other eight pictures and every other page are byte-identical to the pre-run deck.
- `figures/type_mapper-clock_profile_plate_banc03_32types/8.png` — the preview,
  re-rasterized at the folder's 150 dpi (1241 × 1754).
- `data/raw/skeleton_profiles/type_mapper-population-banc207-banc03/` — the new scene
  and panel (git-ignored prefix).
- Pre-run deck and preview 8 archived at `archive/2026-11-18_page8-banc207/figures/`.

## Membership

`data/clock_native_and_mapper/BANC_native_and_mapper.csv` (213 rows) minus every
`type == SMP217` row:

| | rows |
|---|---|
| roster (16's 213) | 213 = 198 claimed + 7 evidence_reached + 2 pooled + 6 not_mapped |
| dropped | 6 — all `SMP217`, all `not_mapped`: `720575941485617037`, `720575941504713666`, `720575941535285226`, `720575941535961882`, `720575941592219688`, `720575941637740405` |
| kept (mapped) | **207** = 198 claimed + 7 evidence_reached + 2 pooled; **42** native labels |

Row placement is `21.row_type_of` (custom annotation if present, else the mapper's
type) — the same law the 213 panel used. Only **s-CPDN3A** changes, **36 → 30** (the
six SMP217 cells were hand-assigned to s-CPDN3A); the other twenty rows keep their
neurons and colours. All 21 rows remain non-empty. The full 207 membership is in
`BANC_207_mapped_rows.csv`.

## Render

A direct DROCAT render at the 213 panel's own settings, stamp `banc207-banc03`:

- `21.render_overlay` → one scene, 21 layers, legend `clock population`; tube mode,
  native BANC mesh α 0.03, neuron α 0.2, viewport 1600 × 900 at scale 2, front,
  `auto_crop=False`. **220.9 s**; the scene holds exactly the 207 bodyIds and **0**
  SMP217 (checked file-by-file in the scene folder).
- Profile 3200 × 1800, cropped with page 1's BANC unified crop box from the 213
  record's plate manifest (`records/2026-10-11_type_mapper-banc-213-pages-banc213-banc03/`):
  `[702, 603, 2563, 1193]` → **1861 × 590**, byte-identical in shape to the 213 panel.
- Outline bbox delta vs the 213 panel: **[0, 0, 0, 0] px**; 0 pixels clipped. Pixel
  difference is confined to the s-CPDN3A arbors (1,976 pixels >8 luma), i.e. the six
  removed neurons and nothing else.
- DROCAT **`ba000de7` clean** (`provenance.json`); the 213 panel it replaces was drawn
  at `35670a2`.

## Deck changes (page 8 only)

- **Row label** `Each volume's roster` → **`Mapped populations`** (user decision,
  2026-11-18); its count line `219 / 242 / 213` → **`219 / 242 / 207`**.
- **BANC row-2 picture** replaced in place at the same box (left 4,994,553 EMU,
  top 2,077,430 EMU, 1,778,860 × 564,134 EMU):
  old `a12b2df81a7c…` (the 213 panel) → new `f677f1301888…` (the 207 panel).
- **BANC caption** `213 neurons / 43 native types` → **`207 neurons / 42 native types`**.
- **Page note** `(FAFB 21, male-CNS 40, BANC 43)` → `(FAFB 21, male-CNS 40, BANC 42)`
  — the note's type count follows the row that now names 207 neurons.
- Deck **14 pages**, 9 pictures on page 8; sha256 `0b11e6fd6cd3…` → `fa4fa09f7f20…`.
- Preview 8 is a LibreOffice → PDF → `pdftoppm -r 150` rasterization, the folder's own
  style (149.987 dpi, 1241 × 1754); the page was read back from that PDF and shows the
  new label, counts and picture with no clipped text.

## Gates

- Page 8 holds nine pictures: exactly one blob changed, the eight others are
  byte-identical to the pre-run deck.
- Every other page's picture-digest multiset is unchanged; page count stays 14.
- Page 8 reads `Mapped populations` / `219 / 242 / 207` /
  `207 neurons / 42 native types`; the note carries `BANC 42`.
- The embedded picture blob equals the new panel's file sha256
  `f677f13018880880fdcef9ba4e95b8c973693ee2ad60b9e63f63a3eb47b4a67a`.
- Pre-existing overflow is unchanged: slides 2 and 3 each report one overflowing shape
  before and after the patch; the patch added none.

## Caveats

- The page note still cites **DROCAT `674aa53` (dirty)** — the grid page's original
  compose provenance, carried by the other eight panels. The 207 panel was drawn at
  `ba000de7` clean; its provenance is this record and `run_manifest.json`.
- The six SMP217 neurons are not removed from BANC's 213-cell annotation — they are
  simply not drawn on page 8 row 2. Row 1 (claims 198) and row 3 (validated 197) are
  different bases and are untouched.
- Page 8 no longer shows BANC's 213-cell landscape as a portrait. `article-level/
  figure_index_20261117.md` (S2A: "BANC 213 neurons across 43 labels (207 mapped plus
  six unmapped)") and the Figure S2A legend describe the old row and were **not edited
  here** — they need a separate article-level update.
- The 21-type base decks (`type_mapper-clock_profile_plate_banc03.pptx` and siblings)
  are untouched.
- `--skip-render` reuse is guarded by `21.render_overlay`'s marker
  (`marker_BANC_overlay_neurons = 207`, the 21 layer names); a stale scene cannot be
  reused silently.

## Reproduction

```bash
~/anaconda3/envs/drocat-4.5.0/bin/python analysis/306_page8_banc207.py --dry-run
~/anaconda3/envs/drocat-4.5.0/bin/python analysis/306_page8_banc207.py
```

`--dry-run` re-derives the 207 set and the crop box and writes nothing. The full run
renders only when the 207-marker scene is absent; the deck patch is idempotent by the
pre-run sha gate (`0b11e6fd…`), so a second run refuses rather than double-patching.
# validated1: deck page 3 (the validated-basis plate), page 4 (nine snapshots), and the deck reordered

**Date** 2026-10-04 · **Script** `analysis/28_validated_plate_and_grid.py --stamp validated1` (new; the
only existing file touched is `21`, this session's own, to parameterize its renderers by volume)
**Datasets** `male-cns:v1.0` (245), `flywire_FAFB_v783` (242, reused), `banc_v888` (196)

## Question

Pages 1-2 draw each volume on the FAFB mapping's claims (204 / 242 / 198) and pages 5-6 draw BANC on its
own annotation (213). What do the same two views look like on the **validated** populations — male-CNS's
245-neuron route population (`26`) and BANC's 196 after the curator's 17 revalidation failures come out
(`27`) — placing and colouring every neuron by the one FAFB type its `settled_type` names? And can the
three bases be read against each other without leaving the deck's own scale?

## Membership, and the rule that produced it

`settled_type` is `16`'s rule published as a column. `28` does not trust the column — it re-runs
`p16.settled_type(custom_annotation, fafb_mapped_type)` over all 441 rows and refuses on any
disagreement: **0 mismatches**, and the basis censuses reproduce `26`/`27`'s own records.

| volume | neurons | tiers | settled by curation | settled by the mapper's sole type |
| --- | --- | --- | --- | --- |
| male-CNS | 245 | 204 claimed + 15 pooled + 26 route-added | 34 | 211 |
| FAFB | 242 | §0's axiom, page 1's pixels | — | — |
| BANC | 196 | 181 claimed + 2 pooled + 7 evidence-reached + 6 not mapped | 6 | 190 |

All 21 rows are non-empty in both volumes. **8 rows differ from page 1's claim basis:**

| row | MCNS 198-basis → 245 | BANC 198-basis → 196 |
| --- | --- | --- |
| l-LNv | 8 → 8 | 5 → 6 |
| LPN | 6 → 6 | 7 → 6 |
| APDN3 | 12 → 12 | 7 → 12 |
| s-CPDN3A | 31 → 37 | 30 → 31 |
| s-CPDN3B | 22 → 23 | 16 → 16 |
| s-CPDN3C | 16 → 36 | 20 → 19 |
| s-CPDN3D | 25 → 39 | 39 → 34 |
| s-CPDN3E | 24 → 24 | 17 → 15 |

The male-CNS movement is `24`'s allocation landing the 26 route-added neurons on s-CPDN3 letters
(+6/+1/+20/+14); the BANC movement is the 17 removals concentrated in s-CPDN3D (−5) and s-CPDN3E (−2)
against the +5 APDN3 and +6 SMP217 that the annotation basis had already added.

## Geometry

Both new columns came out with **the same crop boxes as the pages they sit beside** — male-CNS
`[522, 1252, 965, 2237]` (identical to `full5`'s) and BANC `[615, 1181, 713, 2551]` (identical to
`banc213`'s) — so the aspects are unchanged (1.718 / 2.009 / 3.153) and page 3 holds page 1's
millimetres to **0.004 mm**: F 25.73, row 12.81, pitch 0.25, gutter 34.0, block 116.63 mm. Adding 41
male-CNS neurons and removing 17 BANC neurons did not move either volume's extent.

Panel framing: male-CNS outline delta `[1, 2, 1, 2]` px against a page-3 cell, BANC `[0, 0, 0, 0]`,
both within `07`'s 6 px gate, `check_clipped` empty.

Page 4 is 3 rows × 3 columns at **the plates' own millimetres** — no rescaling — so each panel is
comparable with the plate page that sets its row and with the other eight. The block is 116.62 × 62.43
mm at the top of the page, which leaves the lower two-thirds empty; that is the price of one scale, and
`grid_layout` refuses rather than spilling.

## Cost

| stage | seconds | basis |
| --- | --- | --- |
| male-CNS column (21 layers, 245 neurons) | 107.4 | `full5`'s 204-neuron column was 79.4 |
| BANC column (21 layers, 196 neurons) | 256.2 | `banc213`'s 213-neuron column was 269.3 |
| male-CNS overlay panel | 63.5 | `pop2`'s was 56.6 |
| BANC overlay panel | 227.3 | `banc213`'s was 245.1 |
| FAFB column + 4 reused panels | 0 | page 1's and page 2's bytes |

**654.4 s ≈ 10.9 min** total. These numbers come from the run log: the first `28` render wrote them into
`render_params.json` under a key that both volumes shared, so the sidecar's per-column keys
(`column_seconds_<COL>`, `overlay_seconds_<COL>`) are empty for this generation and
`run_manifest.json` records `null` rather than the wrong figure. A `--force-render` fills them in.

## The deck afterwards

8 pages: **1** claims plate, **2** BANC-213 plate, **3** validated plate, **4** nine snapshots, then the
previous pages 2, 3, 4, 6 behind at positions 5-8. Pictures per page `[63, 63, 63, 9, 3, 12, 3, 3]`,
`overflow = []`, `check_deck` clean before and after. Verified against the source files, not the script's
own claims: pages 1-3 each embed exactly their 63 cell crops, page 4's 9 shapes carry the 6 distinct
panels (rows 1-2 legitimately share male-CNS and FAFB bytes), and every page that existed at git HEAD is
still present with its own picture list. All eight previews re-emitted under their new numbers
(`figures/type_mapper-clock_profile_plate/{1..8}.png`), nothing pruned.

## Four defects, all in the new code, all caught before shipping

1. **An invariant keyed on slide part names fires on a correct deck.** The first check compared
   `partname → pictures` before and after the save; a reorder renumbers parts when the package is
   written (the page that was `slide5.xml` became `slide2.xml`), so a perfectly reordered deck looked
   corrupted and the message told me to restore from git. The invariant is now a **multiset of picture
   lists**, which is what a reorder actually preserves.
2. **A comparison that can never be true.** `digest()` truncated to 16 hex chars, the page checks to 12,
   so page 3 "did not embed the 63 cells it was built from" while embedding them exactly. One
   `blob_digest()` helper now feeds both sides — a check that always fails is worse than no check,
   because the next author fixes the page instead of the predicate.
3. **Two stages, one sidecar key.** `column_seconds` written by both the male-CNS and the BANC column
   into the same stamp-level `render_params.json` made a 107.4 s render read back as 256.2 s. Keys are
   now per column.
4. **Logs that name the wrong script.** `28` calling `21`'s renderers printed `[21]` lines, which would
   have made a future reader look for the wrong run. A `tag` parameter carries the caller's identity.

## Decisions

- Colour is not re-derived: `settled_type` is one of §0's 21, so the palette `04` loads keys to it and
  page 3 shares page 1's hues by construction. The palette SHA-1 chain is checked against `full5` before
  anything renders.
- Page 4 first shipped at the plate scale (1:1) to keep one scale across the deck; the user then chose
  a uniform **1.6×**, which is what the page carries now. Uniform is the point: one factor stated in
  the note, all nine panels the same, so the grid still compares with itself and the conversion to
  the plates' mm is written on the page rather than remembered.
- `28` owns two pages by exact title and re-orders the whole deck, so a re-run is idempotent; the chain
  after any `05` run is now `05 → 07 → 08 → 13 → 21 → 28`.

## Second pass (same day): the grid at 1.6×, the deck cut to six pages, and the front matter rewritten

The user asked for three things after seeing the first pass: **×1.6** for the grid panels, **simplified
headers on pages 1-4** that are neither covered by the images nor off the page, and **removal of the two
overlay pages** the grid subsumes. Doing them properly required rendering the deck as a real viewer does —
`soffice --headless --convert-to pdf` then `pdftoppm` — and that exposed a defect no gate had ever seen.

**The headers were broken on pages 1, 2 and 3 before this run touched them.** Each page's head box is 8 mm
tall and holds a 14 pt title plus a multi-sentence provenance note; the box is only `block_w` = 116.6 mm
wide, so the title wrapped to two lines and the note wrapped to four, and python-pptx text boxes **do not
clip** — the overflow drew straight down through the first two rows of profiles, colliding with the
`l-LNv`/`s-LNv` gutters and with the `male-CNS (v1.0)` / `FAFB (v783)` column headers. Every numeric gate
passed; every preview canvas looked clean, because `05`'s canvas draws the title line only. The same class
of bug was already in the register for canvases ("preview captions wider than their column") and it had
never been applied to the deck itself.

`28` now owns the front matter: a full-width box (12 → 198 mm), an 11.5 pt title on one line, a 6.5 pt
note on one line, and the column headers nudged to the band's bottom (8.6-12 mm, still 1 mm clear of the
first image row at 13). Each page's own `DROCAT <sha>` and dirty flag are **parsed forward from the text it
already carried**, so page 1 still cites `76777ad`, page 2 `f35e965`, pages 3-4 `3a5593b` — nothing retyped.
Final notes are 125 / 129 / 139 / 129 characters, one line each.

**Two of my own defects came out of the same render.** The first nudge used `top < 30 mm` to find the
plate pages' column headers, which also caught page 4's at 18 mm and dragged them up into its note,
detaching them from their panels — the guard is now `3.4 ≤ top < 14.85 mm`, i.e. "inside the plate band".
And the ×1.6 scale had to be kept off the label gutter and the captions: scaling everything would have
made a 186.6 mm block on a 186 mm page, so the block is `34 + 1.6 × 82.6 = 166.2 mm` and `grid_layout`
refuses if that ever exceeds the usable width.

**The deck is now six pages**: 1 claims plate, 2 BANC-213 plate, 3 validated plate, 4 the nine snapshots
at 1.6× (block 166.2 × 88.5 mm), 5 the BANC-sets page, 6 the male-CNS-sets page. `07`'s and `21`'s
single-basis overlay pages are dropped **by title** and their previews pruned (`7.png`, `8.png`), while
their panel files stay on disk because page 4 embeds them — so the drop loses no content, and the gate
that says so is page 4 embedding its nine panels. Re-running `07` or `21` re-adds a page that the next
`28` drops again; that is the documented order, not a conflict.

Measured after the change: `pictures/page [63, 63, 63, 9, 12, 3]`, `overflow = []`, `check_deck` clean
before and after, head boxes 1.5-8.1 mm against column labels at 8.6-12.0 and images from 13.0 on the
plates, and 1.5-8.1 against labels at 18-22 with panels from 24 on the grid. Verified by eye in the
LibreOffice render, not only by geometry.


## Next

- **Not quotable**: `provenance.json` says DROCAT `3a5593b`, `drocat_dirty: true`. Unlike the `banc213`
  chain this one is a single tree (both renders' `rendered_at_drocat` and the compose agree), so a
  clean-head `28 --force-render` re-grades pages 3 and 4 without changing what they assert.
- If `26`/`27`'s tables move — or the 2 × 2 grid's `full` cells re-baseline the claims — page 3 and the
  grid's third row re-run from the tables; nothing here is hand-typed.
- The grid's scale is settled at **1.6×** by the user; the width ceiling is 1.83× (the block would then be
  186 mm edge to edge), so any further growth has to trade the gutter or the captions, not the panels.
- Rendering the deck through LibreOffice should become a standing check for any change to a page's text,
  not just this one: it is the only surface that shows what a non-clipping text box actually draws.

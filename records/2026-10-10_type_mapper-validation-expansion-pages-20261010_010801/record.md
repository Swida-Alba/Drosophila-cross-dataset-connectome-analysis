# 2026-10-10 — `45` fifth pass: its seven pages re-rendered at neuron alpha 0.8, and the deck rebuilt in owner order

**Script:** `analysis/45_validation_expansion_pages.py` (`--render-only` then `--skip-render`, stamp
`20261010_010801`). **Datasets:** `flywire_FAFB_v783` (§0), `male-cns:v1.0`, `banc_v888`. **DROCAT:**
`d02369e`, **`drocat_dirty: true`** — see Grade. **This folder is the deliverable compose**; two sibling
folders hold the same pass's other acts —
`…-20261010_010801-render-only/` (the seven scenes) and `…-20261010_010801-scratch-compose/` (the
rehearsal against a `--out-deck` copy) — because `be.new_record` keys on topic and the code gives a
probe its own topic so it cannot overwrite a deliverable's manifest.

## Why this pass exists

The user set neuron alpha 0.8 for the crop-scheme pages (`52`, §2.35) and, asked whether the deck
should carry that alpha through or keep two grades below page 11, chose **re-render `45` at 0.8**. The
inspection that decided the method is `52`'s: `04.NEURON_ALPHA` is 0.6 and `05` refuses to plate a
render whose recorded palette sha differs from `user_data/clock_neuron_palette.csv`, because **the
pixels carry what they were drawn with**. An alpha is the same kind of claim, so `45`'s 0.5 literal
could not be changed by editing PNGs — only by rendering.

## What was rendered

Seven scenes at `neuron_alpha = 0.8`, the plate's viewport 1600×900 at scale 2, `04`'s mesh and hues
through `04.load_palette()`: `aggregate-by-settled_type` (3 layers, 15.0 s), `per-neuron` (26 layers,
46.3 s), `verified-addition` (1), `double-claim-by-letter` (2) and `double-claim-per-neuron` (4),
`smp227-by-letter` (2) and `smp227-per-neuron` (6). Each scene's own `render_params.json` records the
alpha, the column, the dataset and the layer count, and every one of the seven was read back and
certified before a page was drawn. `22`'s pages stay at 0.5 by the user's decision, so the deck is
two-alpha and **each page's note line names its own** — the same rule §7 records for a reused stage
reporting 0.0 s.

## The three defects the rehearsal found, and the fourth the live run found

`45 --skip-render` had never been executed against these scenes: the render-only pass ran while the
deck was open in PowerPoint, and the compose was held. Running the whole owner-order rebuild on a
scratch `--out-deck` first (commit `fd068a5`) found:

1. **A scene was identified by its profile COUNT.** `double-claim-by-letter` and `smp227-by-letter`
   both export 2 profiles, so the reuse branch took the newest and handed `5thsLNv_LNd6` labels to the
   `s-CPDN3` scene — `match_png: "'5th-LNv' matched 0 profiles"`. Reuse now keys on the `tag` the
   render itself wrote, plus column and granularity, and **refuses when the recorded
   `neuron_alpha` is not what the script declares**: composing a 0.5 scene under a 0.8 caption is the
   compose-only-re-run-flips-the-grade trap in ink. Both refusals were executed against the wrong
   hypothesis (a stamp with no such tag; the right tag at 0.5), each naming what it rejected.
2. **The project-relative-path rule had three copies** and the one that crashed was in
   `22.build_portrait_deck` — one call deeper than the copy `45` already records fixing. The rule now
   lives once as `05.display_path`, and `05`'s own preview loop, `22`'s two preview reports, `45`'s
   `rel()` and `52`'s `rel()` all delegate to it.
3. **The note said "pixels rendered here" when they were not.** On a recompose the pixels belong to an
   earlier render and only the placement is this run's. The line is now read out of each scene's own
   `render_params.json` — `pixels from the 20261010_010801 render (2026-10-10) at neuron alpha 0.8 in
   the plate's 21-type palette | composed on DROCAT <sha> dirty` — and a run whose scenes disagree on
   alpha refuses rather than captioning both. `22.header_fits` accepted the longer note on all seven
   pages.
4. **The additive-preview check refused a correct rebuild.** It asserted that every preview on disk
   before the append is byte-identical after, which held only while every append wrote at positions
   BEYOND the old last page. Rebuilding in owner order rewrote `10.png` — this run's own page — and the
   gate fired. The invariant is "a preview this run did not write is unchanged"; it now skips the
   positions the run drew and publishes `previews_redrawn` beside `previews_foreign_unchanged`. `52`
   already skipped its own positions, which is the tell that a check written for one append shape
   silently means something else for another.

## The blocked deck, and what the block actually was

The live compose was held for hours by a `~$` lock file that did not mean what the check assumed:
`52`'s own archive step had **moved** the deck out from under the open PowerPoint session, so `lsof`
showed the live path with no handle while the same process held the archived inode and the lock file.
A `~$` file is therefore not proof the deliverable is open, and its absence not proof it is closed —
what mattered was that a Save from that window could write the pre-compose bytes back over the fresh
ones. Nothing was written under it: the render ran (it touches nothing in `figures/`), the rehearsal
ran, and the deck stayed byte-identical to HEAD (`f56ec01eb425`) until the user closed the window.

## The rebuild, verified from the saved package

Reset to `22`'s three pages (15 titles dropped, `already_absent` and `ambiguous_titles` both empty) →
`45 --skip-render` → **3 → 10 pages, 84 pictures, pre-pages unchanged**, its own seven previews
redrawn, eleven foreign previews byte-identical, the eight stale ones beyond the new last page pruned
(`52` then re-appended its nine pages, which is the other record's account). Then, out of the deck's
own bytes: pages 1-3 identical to HEAD's digest lists; all 45 pictures on pages 4-10 hash to files in
the 0.8 crop set and to **no** 0.5 set; ink hue measured coming back out of the saved package against
`04.load_palette` over the 21 §0 types — 45/45 attributable, worst delta **7.8°**, median **4.9°**,
none over 20°, i.e. every letter's hue blended toward white rather than coloured wrong. Looked at
through LibreOffice (pages 3-6), including page 3 at 0.5 beside page 4 at 0.8: the alpha makes the ink
**denser, not wider** — the dev 4-12 and 13-30 bands are identical to three decimals between the two
renders because that is the mesh, while the >90 core share goes 0.094 % → 0.143 %.

## Grade

`drocat_dirty: true` on `d02369e`. The renders were made on the same dirty tree, so there is no
clean-render/dirty-compose split to state this time — but §5 grades the tree, so these pages are a
working figure until DROCAT commits and `--render-only` and the compose are repeated. The deck's pages
1-3 keep annot12's clean `e005a35` pixels, and that is why the deck states its grade per page rather
than once for the file.

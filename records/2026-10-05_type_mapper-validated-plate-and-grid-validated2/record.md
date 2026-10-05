# 2026-10-05 (evening) — `28`: deck pages 3–4 re-rendered on the aligned basis (stamp `validated2`)

**Question.** The validated basis moved twice today (the authorised 27 re-pin, then `35`'s verified
addition), and pages 3–4 still drew the frozen morning cut of 2026-10-04 (`validated1`). With
`data/clock_validated_expanded/` now holding one published table per volume (the MCNS alignment),
what do the validated plate and the nine-snapshot grid say on the live 198-verified table?

**Script.** `python analysis/28_validated_plate_and_grid.py --stamp validated2`. FAFB reused
byte-for-byte (page 1, as always); MCNS and BANC columns rendered fresh (101.7 s / 253.0 s, markers
per column), seven population overlays rendered, pages composed, previews re-emitted. DROCAT
`007b862c` **dirty** in this run's `provenance.json` — a **working figure** (§5/§8): quotable after
a committed-DROCAT re-render, exactly like every render-derived artifact here.

## The three passes

1. **Crashed at composition** — the plate cells had rendered (both columns complete, markers
   written), then the page-3 note builder hit `KeyError: 'tiers'`: `load_validated` computed the
   tier census but never stored it on its per-volume dict. Fixed by storing the measured census;
   the note text was also rewritten to the aligned story (it still said "213 minus the 15
   rejections", arithmetic that the +1 addition broke) naming all five BANC tiers.
2. **Crashed at the first overlay** — `21`'s `render_overlay` fresh-render path returned a
   2-tuple while both callers (`21` itself and `28`) unpack three. The reuse tuple had grown
   `drew` and the fresh path, **unexercised since `validated1`**, was left behind. The MCNS
   overlay pixels had landed before the unpack, so pass 3 reused them through the marker; BANC's
   overlay rendered fresh on the fixed return (`wrote[0], secs, True`). Pyflakes ran clean over
   both files — a wrong arity is not a lint finding. Recorded in AGENTS §7's register.
3. **Green**: 8 pages, pictures/page [63, 63, 63, 9, 12, 3, 12, 4], overflow 0, page 3's layout
   holds page 1's millimetres to 0.004 mm, all header/note bands measured to fit.

A `--skip-render` recompose then refreshed the record only: the manifest's summary basis string
still said "BANC 196 (27)" (a stale prose constant the gates never see — no visible text carries
it); it now reads "BANC 198 verified (27+35)".

## What changed on the pages

- **Page 3**: BANC's column plated on the 198-verified table — DN1pD 8 neurons (5 mapper +
  2 eye-retyped + SMP540), DN2 3, DN1pC gained, s-CPDN3A 31, s-CPDN3C 19, s-CPDN3D 35, s-CPDN3E 14,
  LPN 6; twelve rows carry the `*` differ-from-page-1 marker, matching the note's count.
- **Page 4**: the grid's BANC-basis row captions read 198. **Layout byte-stable**: the page's ink
  extent is identical to the committed `validated1` preview (rows 14–873 of 2376 in both) — the
  grid page's vertical balance is its established design; only the BANC-row content moved.
- **Pages 1, 2, 5–8 re-emitted byte-identical** — the invariance proof that the run touched only
  its own pages.

## Verification

Visual judge over the two previews: page 3 **pass** (63 cells, 12 stars matching the note, counts
summing 245/242/198, no overlap or garbled glyphs); page 4 sound on content, and the one issue it
raised (vertical imbalance) measured as pre-existing, not a regression. Consumer gate: `28
--dry-run` green before the render (the re-pinned `VALIDATED["BANC"]` tiers).

## Decisions

- Fresh render, not `--skip-render` on `validated1`: the BANC membership moved in 12 rows, so the
  old cells could not witness the new basis (`21.marker_owns` would refuse).
- New stamp `validated2`; `validated1`'s renders stay in place untouched.
- The deck bytes were backed up to `/tmp` before the first pass (30's lesson: never lose the
  live deliverable to a crashed compose).

## Next

- A quotable re-render after DROCAT commits (the standing caveat for every render here).
- The deck is open in PowerPoint: reload before saving — the on-disk file is this run's.

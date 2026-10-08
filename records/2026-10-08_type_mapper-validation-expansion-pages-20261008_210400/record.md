# 2026-10-08 — `45` second pass: the `5thsLNv_LNd6` double claim joins the deck (pages 7-8)

**Question.** The user asked for the male-CNS `5thsLNv_LNd6` split over the two FAFB clock types
`5th-LNv` and `LNd_CRY+_ITP+` to be added to the validation-expansion deck, with an edge list
written and visualized. The edge list and its network are `47`
(`records/2026-10-08_type_mapper-5thslnv-lnd6-double-claim/`); this run puts the same four neurons
into the deck as skeletons, which is the grain a profile can carry.

**Script.**

```
python analysis/47_5thslnv_lnd6_double_claim_network.py --stamp 20261008_205900
python analysis/45_validation_expansion_pages.py --stamp 20261008_210400 --blocks double
python analysis/44_export_network_backups.py
```

**Versions.** `male-cns:v1.0`; DROCAT `5711d0d`, **`drocat_dirty: true`** → the two new pages are
working figures. Pages 1-3 (annot12, clean `e005a35`) and 4-6 (this morning's render on
`55d6a62`) are untouched and keep their own grades — the deck is now a three-grade file and each
page's note line says which act drew it.

## What the deck looks like now

| page | pictures | whose |
| --- | --- | --- |
| 1-3 | 3 / 22 / 14 | `22` annot12 — BANC's 22 curated `unmatched` neurons |
| 4-5 | 3 / 26 | `45` first pass — male-CNS's 26 `route_added`, merged by letter then per neuron |
| 6 | 2 | `45` first pass — BANC's verified addition `SMP540`, framed twice |
| **7** | **2** | **`45` this pass — the double claim, one panel per claiming letter** |
| **8** | **4** | **`45` this pass — the four neurons the mapper named twice, one portrait each** |

8 pages, 76 pictures, deck `sha256 85f9025438ee…`; the pre-append bytes are at
`archive/2026-10-08_superseded/210613/figures/`. **`6 → 8` pages with every pre-existing page's
embedded-picture digest list unchanged**, and previews `1-6` byte-identical (`7-8` are new).

* **Page 7** draws one panel per FAFB letter holding the two neurons that letter CLAIMS
  (`5th-LNv` 12254 + 13531, `LNd_CRY+_ITP+` 11901 + 14633), each in that letter's plate hue over
  the male-CNS mesh, at the band's natural 88.96 mm panel height.
* **Page 8** is four portraits in two bands of 2 (grid 2 × 1 per band, 90.5 × 53.67 mm cells —
  bigger than page 5's, because four neurons deserve to be seen). Every caption carries the
  instance, the bodyId, the claiming letter **and the other letter the mapper validly claims**:
  `5thsLNv_LNd6_R 12254 [also validly: LNd_CRY+_ITP+]`. That bracket is the whole point of the
  page — the deck shows the claim, the caption refuses to let it read as the only name.

## Why this pass was a second run and not a re-render

`45` grew a `--blocks` list (`route`, `addition`, `double`) and a per-block title check, so
appending the third block opens the live deck and adds two pages without touching the five already
in it. The gate is deliberately strict: if a block's titles are present at all, the run refuses
rather than appending a partial second copy.

Two things the refactor exposed, both fixed before anything shipped:

* **Call arity in a path the new run would not take.** `scene_for` returns `(scene, page, pngs)`;
  the rewritten block bodies unpacked two values, and only the `double` block executed on the first
  try — `route`/`addition` would have failed the same way on any later run. They are now executed
  for real against a scratch copy of the pre-append deck (`--out-deck`, see below), which reproduces
  `3 → 6 pages, 70 pictures, pre-pages unchanged` exactly. This is AGENTS §7's *return shape that
  only the reuse path exercises*, met from the other side.
* **A scratch run must not write into a real run's record folder.** The first probe reused the
  composed run's `--stamp`, and `be.new_record` keyed on it, so it overwrote that record's
  manifest. The manifest was restored from git, and a scratch or render-only run now gets its own
  topic (`…-scratch-compose`, `…-render-only`). `--out-deck` also resolves its path and skips the
  archive step, because a deck outside the deliverable tree has no prior generation to preserve.

## Reading rules

* Page 7's panels are the CLAIMS (2 + 2). The two-way union is `47`'s figure, where the second
  letter is drawn as a faint edge; the deck cannot draw a faint edge, so it says it in words on
  every caption instead.
* The settlement is `03`'s curation from the profiling run
  `profiling_MCNS_5thsLNv_LNd6_20260924_170711`, not a mapper verdict.
* Neither page recomputes anything: `47.read_rows()` is imported and called, so the deck and the
  network are one derivation gated four ways (`15`, `16`, `26`, the curated file) rather than two
  readings that can drift.

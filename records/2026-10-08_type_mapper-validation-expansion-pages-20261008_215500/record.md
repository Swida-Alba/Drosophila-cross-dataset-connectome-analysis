# 2026-10-08 — `45` third pass: `SMP227` joins the deck as pages 9-10

**Question.** The user asked the validation-expansion deck to carry "the visualizations of `SMP227`
and `5thsLNv_LNd6` (MCNS) with per-neuron profiles, as added pages", noting that some of it was
already there. It was: pages 7-8 are the `5thsLNv_LNd6` double claim (two panels + four portraits,
`records/2026-10-08_type_mapper-validation-expansion-pages-20261008_210400/`). What the deck did not
have was `SMP227` — the population `41` drew as a network on 2026-10-06 and never as skeletons. This
run adds it: **page 9** one panel per settled letter, **page 10** one portrait per neuron.

**Script.**

```
python analysis/41_smp227_validated_network.py --dry-run --skip-move     # the refactor, no pixels
python analysis/45_validation_expansion_pages.py --blocks smp227 --stamp 20261008_215500
```

**Versions.** `male-cns:v1.0` and `flywire_FAFB_v783`; DROCAT `36ad234`, **`drocat_dirty: true`** →
pages 9-10 are working figures. Pages 1-3 (annot12, clean `e005a35`), 4-6 (`55d6a62`) and 7-8
(`5711d0d`) keep their own grades; the deck is now **four-grade** and each page's note line names the
act that drew it.

## `41.read_rows()` — the deck and the network are one derivation

`41`'s gated read (the curated edge list against `26`'s `settled_type`, §0, and the weight rule) sat
inside `main()`, so a deck block could only have re-read the same facts a second way. It is now
`41.read_rows(edgelist)`, which `main()` calls and `45.read_smp227()` calls, exactly as `47.read_rows()`
serves `45`'s `double` block. The refactor was proved by `--dry-run` only — the live
`20261007_173315` view is a **quotable** figure on a clean tree, and §7's rule is that a re-derivation
of code is not a reason to re-draw pixels. The dry run reproduced the same reading:
`SMP227: 9 nodes / 12 edges, settled split {'s-CPDN3B': 3, 's-CPDN3D': 3}`.

`pyflakes` caught the refactor's own damage before anything ran: `main()`'s manifest still named
`listed` and `weights`, which now live inside `read_rows()`. Both compiled clean as Python
expressions in a dict literal, and the first crash would have come after the figure was filed.

## What the four extra gates on this population found

`45.read_smp227()` re-derives the settlement through `16.settled_type()` rather than trusting the
column, and measures what the settled letter hides:

* **Four of the six neurons are named by more than one FAFB type.** `42274`/`94735`/`124307` by
  `s-CPDN3C` **and** `s-CPDN3D`, `105297` by `s-CPDN3B`/`s-CPDN3C`/`s-CPDN3D`. Each settles on the
  curator's `custom_annotation` — basis `curated` ×4, `mapper_unique` ×2 — so a caption printing
  only the settled letter would report one name where the mapper named two. That is AGENTS §9's
  complaint about `settled_type` alone, met on `41`'s own population, and it is why every caption on
  page 10 carries `[also validly: …]`.
* **One of the six is not a claim.** `105297` is `pooled` in `16`'s roster, so the panel census is
  **5 claimed + 1 pooled**. The figure says it in the caption (`[pooled, not a claim]`) and in the
  page note, because "the mapping claims six" would be wrong by one.
* Every settled letter must be one the mapper actually named for that neuron — a letter arriving
  from outside its own cell would be a retype, and this population has none.
* The two panels' membership must reproduce `26`'s `settled_type` value counts (3/3), and the six
  ids must be exactly the ones `41`'s filed list wires.

`41`'s view draws the settled split only — the rival `s-CPDN3C` edges are not in the user's curated
list, and this run did not touch that figure. The deck pages therefore say in words what the network
does not show; the two are consistent because they read the same gated rows.

## Pages

| page | pictures | what it draws |
| --- | --- | --- |
| 9 | 2 | one panel per settled letter over the male-CNS mesh: `s-CPDN3B` 3 neurons, `s-CPDN3D` 3, at the band's natural 88.96 mm panel height |
| 10 | 6 | two bands of three portraits (grid 3 × 1, cells 58.67 × 34.79 mm), each captioned `SMP227_L 42274 [also validly: s-CPDN3C]` style, with `[pooled, not a claim]` on `105297` |

Deck `8 → 10 pages, 84 pictures` (3/22/14/3/26/2/2/4/2/6), `sha256 64aca16aa1ec…`, 13,179,656 B;
previews `1-8` byte-identical, `9-10` new; the pre-append bytes are at
`archive/2026-10-08_superseded/215506/figures/`. The append gate — every pre-existing page's ordered
embedded-picture digest list unchanged — passed, and both pages were read back through LibreOffice
(`soffice --convert-to pdf` + `pdftoppm`), because the caption on `105297` is 72 characters in a
58.67 mm column and a python-pptx box does not clip: it wraps to a second line inside its own
caption band and draws nothing over its neighbour, which is what the render shows.

## Files

* `figures/type_mapper-validation-expansion.pptx` + `figures/type_mapper-validation-expansion/{9,10}.png`
* scenes `data/raw/skeleton_profiles/type_mapper-validation-expansion-20261008_215500/MCNS/plot-3d_*`
  (git-ignored), 12.3 s and 16.3 s, kept in each scene's `render_params.json`
* cells `data/processed/type_mapper-validation-expansion-20261008_215500/{smp227_bytype,smp227_portraits}/`
* `expansion_pages_manifest.json` here, with the input digests (`26`'s table, `41`'s filed edge list)
  and the `pages_before_digests` the append was gated against

## Next

`45 --blocks` now defaults to `route,addition,double,smp227`, so a full rebuild of the expansion
draws all four blocks; a block whose titles are already in the deck refuses the run rather than
appending a partial second copy. If `SMP227`'s network is ever widened to show the rival
`s-CPDN3C` edges as `47` does, `41.read_rows()` is the single place that answer has to come from.

# 2026-10-08 — `45`: the deck becomes `type_mapper-validation-expansion.pptx` and grows three pages

**Question.** The user renamed `figures/type_mapper-tmvev_unmatched-annotated.pptx` to
`type_mapper-validation-expansion.pptx` and asked the deck to carry the OTHER half of the expansion
argument: male-CNS's 26 `route_added` neurons (`CB4091` 20 + `SMP217` 6) merged with their
individual profile breakdown, and BANC's single verified addition `SMP540`
(`720575941461367507`), the one `DN1pD` of `32`–`35`.

**Scripts.** The rename is one `git mv` of the deck and one of its preview folder, done by hand so
history shows a rename rather than a delete/add:

```
git mv figures/type_mapper-tmvev_unmatched-annotated.pptx figures/type_mapper-validation-expansion.pptx
git mv figures/type_mapper-tmvev_unmatched-annotated      figures/type_mapper-validation-expansion
python analysis/45_validation_expansion_pages.py --stamp 20261008_202200 --render-only
python analysis/45_validation_expansion_pages.py --stamp 20261008_202200 --skip-render
```

**Versions.** `male-cns:v1.0` and `banc_v888`; source tables `26`/`42`/`25`/`35` and the curation
`user_data/banc_verified_additions.csv`, all hashed in the manifest. DROCAT `55d6a62`,
**`drocat_dirty: true`** → **the three appended pages are working figures**; annot12's three pages
were rendered on a clean `e005a35` and their pixels are unchanged, which is exactly why the deck is
now a two-grade object and each page's own note line says which act drew it (AGENTS §7).

## The deck, read back from the saved file

| page | what it holds | pictures |
| --- | --- | --- |
| 1–3 | `22` annot12's three disposition pages — **untouched** | 3, 22, 14 |
| 4 | the merged male-CNS expansion, one panel per settled letter: `s-CPDN3A` 6, `s-CPDN3C` 14, `s-CPDN3D` 6, each drawn in that letter's plate hue over the male-CNS mesh | 3 |
| 5 | the same 26 neurons, one portrait each, in three letter bands at grid 4 × 4 (35.2 × 20.88 mm cells), every caption carrying the source name (`CB4091` / `SMP217`) and `26`'s grade | 26 |
| 6 | `SMP540` framed twice — whole-brain frame above, content crop below, 150 mm wide each, page content ending at 150.7 mm | 2 |

70 pictures total. **The append is additive, measured twice:** the run compares each pre-existing
page's ordered list of embedded-picture digests before and after, and the check was repeated
independently here against `git show HEAD:…annotated.pptx` — the three original pages' digest lists
are identical (`True`). Previews `1-3.png` are byte-identical, `4-6.png` are new, nothing was
pruned. The pre-append deck bytes are at `archive/2026-10-08_superseded/203027/figures/`.

## What `22` and `05` had to give up

Four changes, each one a place where a second copy of a rule would have drifted:

* **`22.deck_path()`** is now the only place the deck is named (`<producer>-validation-expansion[-scope].pptx`).
  `45` composes through it and refuses outright if the OLD name still sits beside the new one — the
  two-live-copies trap `AGENTS.md` §7 already records for the network views, applied to a deck.
* **`22.build_portrait_deck`** gained a caption vocabulary (`short=` / `hue=`). Its default is the
  disposition maps; male-CNS's groups are FAFB letters, so `45` passes the letter and its plate hue
  rather than letting a male-CNS page print `fragment` over a neuron that is nothing of the sort.
  One builder, two vocabularies.
* **`22.build_bytype_deck`** gained `column=`, because the count line under each label said
  `n BANC` for a page of male-CNS rows.
* **`05.build_deck`** gained `slide_start=`, and this one was a latent defect rather than a
  convenience: it numbered its previews from its own first page, so an appended aggregate would have
  written `figures/<stem>/1.png` **over the deck's real page-1 preview**. `22` never hit it because
  its own aggregate page is page 1 and its second aggregate page goes through
  `build_class_columns_deck`, which already took a `slide_start`. Measured on this run: previews
  `1-3` unchanged, `4-6` new.
* `22`'s compact-row rule for the aggregate page was reached on the first compose — three 89 mm
  panels need 279 mm of a 261 mm band — so the builder now spends the inter-row slack first and only
  then solves the panel height (83.0 mm here), printing what it did. The refusal stays for a page
  whose ROW COUNT cannot fit at any readable height.

## Why the pixels were rendered before the deck was touched

`--render-only` exists because the deck was open in PowerPoint (`~$…`, 19:10) when this round
started, and a save from that window overwrites whatever a script places — the same trap `22`
records for this file. The scenes do not depend on the deck, so the gate order is: render and gate
everything that can be gated, refuse to write anything in `figures/` while either name is locked,
and compose with `--skip-render` once the lock is gone. `render_params.json` lives in the scene
folder, so the recompose still reports what the render cost — 84.9 s for the 3-letter aggregate,
47.5 s for the 26 per-neuron layers, 10.9 s for the addition — instead of recording a reused stage
as free.

## Reading rules

* Page 4 and page 5 are the same 26 neurons as `42`'s network, and `42` remains the gate on the
  letters: nothing here recomputes an allocation. The ids are read from `26`'s table AND from
  `42`'s filed edge list AND from `25`'s pack table, and the run refuses if the three disagree.
* `hold 14 / ready 12` is in every portrait caption because `26`'s manifest is the only place the
  grade lives; the page does not upgrade a held neuron by drawing it.
* Page 6's neuron is in **no pool and no claim** — that is §9's finding about `SMP540` — and the
  note line states the window is never strong (best rank_union −0.34) beside the `adopt ready`
  grade, so the page cannot be read as a mapping claim.
* The deck's title lines all begin `Validation expansion — `, which is what `find_titles()` uses to
  notice that its own pages are already present and refuse a second append.

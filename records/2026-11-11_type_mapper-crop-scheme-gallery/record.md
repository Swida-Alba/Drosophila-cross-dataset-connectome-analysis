# 2026-11-11 — crop-scheme rebuild: the ink override, and a mis-target reverted

## What this run was

The first attempt at the user's ink override (retyped CB2989 `720575941473335616`, darker
non-green ink — `NEURON_HUE_OVERRIDE` in `52`) ran **against the wrong deck**: without
`--out-deck`, `52.target_deck()` names the ORIGINAL
`figures/type_mapper-validation-expansion.pptx`, while the article's banc03 copy is always
produced via `--out-deck` (the 2026-10-29 record's reproduction command). This run replaced that
old deck's 9 crop-scheme pages (19 pages, deck sha after the run `3353c6a738bfe090…`, manifest
`deck.sha256`) with pixels from stamp `20261110_ink8e24aa` — a population the old deck's reader
never asked for.

## Revert

The run itself archived the pre-run deck at
`archive/2026-11-11_superseded/130753/figures/type_mapper-validation-expansion.pptx`, whose
sha256 equals `git show HEAD:…` (`826f614913087f8e…`) — the pre-run working tree was identical to
the committed state. The deck and its previews 11–19 were therefore restored with
`git restore`, returning the old deck byte-exactly to HEAD (`826f614913087f8e…` re-verified
after the restore). The old deck holds NO ink-override pixels.

## The real run

The banc03 deliverable run followed immediately, with `--out-deck
figures/type_mapper-validation-expansion_banc03.pptx`, and is documented in
`records/2026-11-11_type_mapper-crop-scheme-gallery-probe-run/` (52's `--out-deck` runs are
keyed "probe" by its own manifest wording) plus this folder's role as the mis-target record.

## Lesson

`52`'s default deck is the non-banc03 validation deck; every banc03 crop-scheme run must pass
`--out-deck` explicitly, including live ones.

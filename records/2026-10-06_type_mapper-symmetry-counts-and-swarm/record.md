# 2026-10-06 — `38`: the left/right counts on pages 1–3, and the symmetry swarm as page 5

**Question.** `36`/`37` published the per-type left/right symmetry of the deck's page 1–3
populations (BANC's sides completed by the validated skeleton-density assignment). Can the plates
carry those counts — one `left|right` caption per cell — and can the nine dataset-x-basis
populations be summarised as a swarm figure in the deck, right after the nine-snapshot grid it
corresponds to (the user's placement: "insert after the page 4")?

**Script.** `python analysis/38_symmetry_counts_and_swarm.py` (+ the spec-styled plotter
`analysis/_symmetry_swarm.py`). Style per the user's `SWARM_BAR_PLOT_SPEC.md`, overridden only in
colour: swarms use each dataset's brain-mesh hue (`04.BRAIN_MESH_HEX`: MCNS #1F77B4, FAFB #FF7F0E,
BANC #2CA02C); bars carry a visible opaque edge; swarm points have no edge, alpha 0.6; axes-area
sizing; top/right spines hidden; Arial; `svg.fonttype='none'` (PowerPoint-safe SVG) + 300-dpi PNG.

**What changed in the deck.**

- **Pages 1–3**: 63 count boxes each (189 total) — one `left|right` caption per cell, 4.5 pt
  Arial #333, named `lr_count:<basis>:<column>:<type>` so a re-run refuses rather than
  double-writes. Every page's picture digests verified unchanged across the annotation.
- **New page 5** (inserted after the grid by moving its `<p:sldId>` entry, the way `28` reorders):
  title + one-line note + the swarm PNG. Nine groups (3 page bases × 3 datasets), one point per
  type, bar = mean symmetry, errorbar = ±1 sd over the 21 types. Figure sources:
  `data/processed/type_mapper-symmetry-swarm-20261006_022030/{symmetry_swarm.svg,symmetry_swarm.png}`.
- **Previews 1–9 re-emitted** (the deck is 9 pages now; 30's tier pages moved to 8–9).

**`28` made the page a first-class optional.** Its `DECK_ORDER` gains `p38.SWARM_TITLE` after the
grid (imported, not retyped) and `reorder` learned `optional=()`: the title may be absent (a deck
`38` has not touched yet) and is the only title allowed to exist without an order slot — measured
both ways in memory (9-page deck: order held, every page kept its own pictures; 8-page synthetic:
reorder passes). So `28` alone stays safe to re-run, and the run order after any owner rebuild is
`05 → 07 → 08 → 13 → 21 → 28 → 38` (an owner rebuild wipes the count boxes; `38`'s names make the
double-write refuse loudly).

**Failure ledger from this run** (each fixed before anything was written, except the last):

1. EMU→mm is **36,000** per millimetre — first written as 127,000 (points) and then 360,000; the
   column-match gate failed loudly both times.
2. The new slide cloned its layout's empty placeholders, and `p08.page_title` reads the FIRST text
   frame — the page titled "" until the placeholders were stripped.
3. **`archive_superseded` before a gate that can fail leaves the deliverable moved away on a
   crash**: the swarm-page digest gate referenced `pic.image.sha256` (no such attribute), the run
   died after the deck had been archived, and `figures/` held no deck. Restored from the archive
   copy, gate fixed to compare against the PNG file's own sha256, re-run green.

**Verification.** Picture digests unchanged on pages 1–3 across the annotation; the saved deck
re-opened and checked per page (every pre-existing page keeps exactly its pictures; the swarm page
embeds exactly the PNG's bytes); titles in the expected order; visual judge over previews 1, 3, 5:
all pass (captions legible inside their cells, nine groups with correct hues, nothing clipped).

**Not claimed.** Annotations and a figure, not a data change: the counts are `36`/`37`'s published
numbers, and no claim set moves.

## Addendum (same session): the p values marked, per `39`

`39` ran the statistics (Friedman per basis; Wilcoxon signed-rank post-hoc, Holm within basis) and
this script consumes its CSV: the swarm figure now draws one significance bracket per compared
pair within each page cluster — stars + exact Holm p (page 1: MCNS–BANC \*\*, FAFB–BANC \*,
MCNS–FAFB ns; page 2: MCNS–BANC \*; page 3: all ns) — and the note line states the three Friedman
omnibus p values. Two defects the visual judge caught and this run fixed: the brackets started
above mean+sd but the swarm DOTS reach higher (base is now the cluster's dot maximum), and the
embedded figure sat top-packed (now vertically centred). The annotations are idempotent now
(stale `lr_count` boxes are removed and re-added, never doubled), and the swarm page updates IN
PLACE (the own_slide lesson: never drop-and-re-append).

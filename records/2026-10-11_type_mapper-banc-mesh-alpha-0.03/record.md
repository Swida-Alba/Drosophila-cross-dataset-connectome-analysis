# BANC brain-mesh alpha 0.02 → 0.03, both decks regenerated as copies

Date: 2026-10-10 (code + renders) → 2026-10-11 (decks + gate). One run, two user decisions:
① BANC's brain-mesh outline is drawn heavier — alpha 0.03 instead of the shared 0.02; ② the two
decks are regenerated **as copies** — the new decks live beside the originals, which stay at their
standard paths byte-identical.

## Question

Change BANC's mesh alpha and regenerate
`figures/type_mapper-clock_profile_plate.pptx` and
`figures/type_mapper-validation-expansion.pptx` — without replacing either file.

## Code (one derivation, in `04`)

- `04`: `MESH_ALPHA` (0.02, FAFB+MCNS) and `MESH_ALPHA_BANC` (0.03), read through
  `mesh_alpha(column)` / `mesh_alpha_for(dataset)` / `mesh_alpha_text(params)`; `--mesh-alpha`
  becomes an all-columns override (default None → per column); `render_params.json`/manifests
  record `mesh_alpha` as the per-column dict. Plus `CONTENT_THRESHOLD` (below).
- Consumers re-threaded (12 files): 05, 07, 08, 12, 13, 21, 22, 28, 30, 40, 45, 52 — every
  `brain_mesh_color` now derives from `04`; the two hardcoded `(44,160,44,0.02)` tuples (12, 22)
  are gone; notes print `0.02, BANC 0.03` via `mesh_alpha_text`.
- `05.check_clipped` / `05.crop_column` take `threshold` and `bounds`; `crop_column` no longer
  calls DROCAT's `_compute_unified_crop_bounds` (that helper hardcodes tolerance 10, which the
  0.03 mesh crosses everywhere; AGENTS §1 forbids editing DROCAT from here) — it unions
  `content_bbox` at the column's own threshold.
- `21`: `--page1-stamp` / `--claims-overlay-stamp` args; crops its columns with **page 1's stored
  box**; both changed-row censuses compare **sets**, not counts.
- `28`: `--page1-stamp` / `--claims-overlay-stamp` / `--roster-overlay-stamp` args; the two tier
  titles join `38`'s as optional-when-absent in `reorder` (a from-scratch deck cannot carry pages
  `30` has not appended yet).
- `30`: `--banc-sets-stamp` / `--mcns-sets-stamp` resolve the 08/13 membership CSV + panel dirs
  by glob, refusing ambiguity.
- `52`: `--consensus-src VOL=DIR` (the mesh-subtraction consensus must come from same-alpha
  renders); fixed a latent manifest crash (`a["midline_drift_px"]` → `a["midline"]["drift_px"]`,
  two sites — the committed two-key form had never run to completion).
- `22`: the deck build at the compose site forms its path through `deck_path(args.scope)` — the
  inline pre-rename literal `tmvev_unmatched-{scope}.pptx` had survived the 2026-10-08 rename and
  my run was the first `22` compose to exercise it (`45`'s two-live-copies gate caught it).
- `08`/`13`: panel `clipped` flags measure at the column threshold.

## The five traps the gates caught (each changed the code)

1. **The banner.** `04`'s `--skeleton-mode` default is `line`; the plate convention is `tube`
   (full5's params, §7 row 04). The line-mode default bakes DROCAT's line-mode WARNING BANNER
   across the top of every export — dark, full-width, in every cell. No ink threshold separates a
   banner from neurons. The botched line-mode stamp was removed before anything cited it; re-run
   with `--skeleton-mode tube`.
2. **The content threshold must track the mesh alpha.** `05`'s 12 and DROCAT's tolerance 10 were
   chosen when the 0.02 mesh sat below them; BANC's 0.03 tube mesh measures dev 10–40 (neuron
   cores ≥91; the 40–90 band holds 0.65 % of a render's ink), so both instruments read the mesh as
   content — clip gates refuse, and crops would become whole-brain sized (12's own lesson).
   `04.CONTENT_THRESHOLD = {"FAFB": 12, "MCNS": 12, "BANC": 60}`, measured on five tube renders.
   *(Superseded the same night — see the addendum: 60 cropped the mesh out of the plate and the
   correct value is 12 for every column.)*
3. **The mesh used to pin the crop box.** With mesh ink excluded, unified boxes are neuron-driven,
   and a basis whose membership swaps neurons can extend the box by 1 px — which broke `21`'s
   exact box-equality gate AND its unchanged-row pixel-identity gate (a 1 px crop shift resamples
   into thousands of differing pixels). Fix: follower pages crop with page 1's stored box; the
   12 px CROP_MARGIN absorbs the delta (measured 1 px).
4. **A count-neutral membership swap.** s-CPDN3C 20→20 with two members swapped (2 out to DN1pD
   by correction, 2 in from the pool tiers) — `21`'s census compared counts, left the row
   unstarred, and fed it to the pixel gate as "unchanged". Both censuses now compare sets. The
   pixel gate did its job: it refused a page that would have claimed "same neurons as page 1".
5. **`52`'s mesh consensus must be same-alpha.** The consensus built from `validated2` (0.02)
   left the darker 0.03 mesh standing after subtraction; leftover mesh ink inflated member arbor
   boxes to the mesh extent and gate 5 refused the SMP217 fragment scene. Now sourced through
   `--consensus-src BANC=…full5-banc03/BANC`.

Plus the two ordering facts a from-scratch rebuild re-taught: `07`'s population page must precede
`21` (its FAFB-reuse gate requires the pop2 panel to be embedded in the deck), and `28`'s reorder
must tolerate absent tier titles on a fresh deck (30 appends at the end; 38 inserts after the
grid; final order verified identical to the §2.3 map).

## Renders (new stamps; BANC at 0.03, tube; FAFB/MCNS carried over byte-identical by APFS clone)

- `type_mapper-full5-banc03` — `04 --columns BANC --skeleton-mode tube` (+ cloned FAFB/MCNS)
- `type_mapper-population-pop2-banc03` — `07 --no-page --columns BANC` (+ cloned FAFB/MCNS)
- `type_mapper-banc-sets-sets5-banc03` — `08 --no-page` (12 panels), recomposed `--skip-render`
- `type_mapper-mcns-sets-mcns2-banc03` — `13` (MCNS, alpha unchanged; deterministic re-render)
- `type_mapper-banc213-banc03` (+ `population-`) — `21` cells + overlays
- `type_mapper-validated2-banc03` (+ `population-`) — `28` cells + overlays
- `type_mapper-tiers-bt1-banc03` — `30` (5 BANC + 2 MCNS scenes; 6+2 panels reused from 08/13)
- `type_mapper-unmatched-annot-annot12-banc03` — `22 --no-deck` (3 scenes)
- `type_mapper-validation-expansion-banc03` — `45 --no-page` (route/addition/double/smp227)
- `type_mapper-crop-scheme-gallery-banc03` — `52 --no-page` (17 scenes)
- swarm: `data/processed/type_mapper-symmetry-swarm-*/` at stamp `banc03` (`38`)

## Deliverables

- **`figures/type_mapper-clock_profile_plate_banc03.pptx`** (+ `…_banc03/{1..9}.png`) — 9 pages,
  structure identical to the §2.3 map (63/63/63 pictures on the three plates, 9-panel grid,
  swarm, 08, 13, two tier pages).
- **`figures/type_mapper-validation-expansion_banc03.pptx`** (+ `…_banc03/{1..19}.png`) — 19
  pages / 384 pictures, page map identical to §2.30.
- The originals at the standard paths are **byte-identical** to their pre-run state: 30/30 files
  SHA-256-verified against the snapshot taken before any deck run
  (`data/processed/type_mapper-banc03-deck-snapshot/SHA256SUMS`).
- Archive hygiene: `05` and `22` auto-archive the deck they replace; the two copies of the
  ORIGINALS that move created (`archive/2026-10-10_superseded/231922`,
  `archive/2026-10-11_superseded/003153`) were removed after the restore — the originals were
  never superseded. Other archive dirs created this session hold genuine intermediate banc03
  states and stay.

## Visual gate (LibreOffice → PDF → PNG, judged page by page)

- Expansion copy: **pass** — no banner artifacts, no clipped arbors, no garbled text; the BANC
  green envelope reads faint everywhere. The judge's "under-filled" flags on pages 1/3/7/9/14/15/
  17/19 were measured against the original deck: identical content extents (e.g. p3 ends at 62 %
  of the page in BOTH) — that is §2.19's recorded compaction design, not a regression.
- Plate copy: 8/9 pass. Page 6's note line is sheared by the panel row — **pre-existing**: the
  original deck shears the same line at the same position (compared side by side); the copy
  reproduces the current page faithfully. Fixing it means re-designing 08's note, out of scope
  for an alpha change; flagged here for 08's next owner pass.

## Grade

**Working figures.** `drocat_dirty: true` on the render/compose passes (DROCAT `5cded7d` →
`86026e0`, tree dirt from sibling sessions, none of it on this figure's read path) — the same
grade the decks they copy already carry on their 0.8-alpha pages. Not quotable until DROCAT
commits and the runs are repeated.

## Next steps

- `08`'s next owner pass: shorten the page-6 note so its last line clears the panel row
  (pre-existing shear, now measured on both decks).
- If the 0.03 BANC mesh is adopted everywhere (`40`'s scene HTMLs and `12`'s sheets still render
  at their own stamps), re-run those producers when next needed.

## Addendum (2026-10-11, same day): the BANC crop was truncated — fixed

The user caught it on the copies: BANC's full-mesh view was cut down to the neuron skeleton
ink. Trap 2's cure was wrong — the threshold-60 crop measured NEURON extent (cols 781–2341)
while the brain mesh — visible now that it draws at 0.03 — spans cols 710–2554 / rows 614–1182
at ANY threshold from 8 to 12, identical across cells and ~610 px inside the viewport. The
original 0.02 crop (tolerance 10) was the MESH's own extent all along (cols 713–2551): the crop
was always mesh-anchored, and 60 sheared ~70 px off the left lobe and ~210 px off the right.

Fix: `04.CONTENT_THRESHOLD["BANC"]` 60 → **12** — mesh-inclusive, reproducing the original
framing to within 4 px (measured [615, 1181, 714, 2551] on both rebuilt plates vs the 0.02
[615, 1181, 713, 2551]). No clip/crop split is needed: at 12 the tube mesh sits hundreds of
pixels inside the frame, so the single per-column cut keeps its original both-jobs semantics
(05's 12 was always "content, mesh included"). The real cure for trap 2's banner was tube mode,
not the threshold.

Rebuilt through the owner chain with renders reused (crops + composes only): 05 → 07 (its page
must precede 21 — FAFB-reuse gate) → 08 → 13 → 21 → 28 → 30 → 38. `30`'s record-ambiguity
guard relaxed to warn-and-take-newest (same stamp across midnight is §5's normal shape, and
content drift is what the reuse gates measure). Deliverable updated **in place**:
`figures/type_mapper-clock_profile_plate_banc03.pptx` + previews; the original at the plain
path re-verified byte-identical (30/30 SHA-256); tonight's false-supersede archive of the
original removed (`archive/2026-10-11_superseded/011056`).

**Full-scope inspection of the expansion copy** (user asked): pages 1–3 (`22 --framing full`,
the exporter's own frame), page 6 (`45`'s whole-brain SMP540 frame), pages 11–19 (`52`'s mesh
column crops at `content_bbox(12)`) — every BANC mesh view complete; the tighter gallery
columns are that page's own named crop schemes, not truncation. No change needed there.

Visual gate on the fixed plate copy: **pass on all six BANC pages** (1–4, 6, 8) — the judge's
pixel scans found the outline closing on both sides in every panel, with white margin beyond
the mesh.

# 2026-10-10 — `49` third pass: the file naming unified, and the header route added

## Question

The user, on the merged settlement figure (`41`+`47` → `49`):

1. **"unify the file naming"** — the pair filed as
   `5thsLNv_LNd6_SMP227_validated_edgelist.csv` beside
   `MCNS_validated_5thsLNv_LNd6_SMP227_network-<stamp>.html`: the list had no volume prefix and
   read `<subjects>_validated`, the view read `<vol>_validated_<subjects>` — one deliverable
   pair, two naming conventions.
2. **"add a header route like the following BANC files (unify their names, too)"** — `46`'s
   header route (`mapped FAFB type <- BANC type <- BANC bodyId -> validated FAFB type`, the
   user's words of 2026-10-09 as CSV rows and drawn nodes) should exist on the male-CNS merged
   figure too, and `46`'s own pair had the same defect mirrored
   (`BANC_unmatched22_validated_edgelist.csv` vs `BANC_validated_unmatched22_network-…`).

## Script

`analysis/49_smp227_5thslnv_merged_network.py` (`--stamp 20261010_180000`), plus constant
renames in `analysis/46_banc_unmatched22_network.py` (`CSV_NAME`) and
`analysis/52_crop_scheme_gallery.py` (`LIST_46` + docstring) so the renamed BANC list's
readers follow. `44` gained the repo's `be.preserve_prior_manifest` call (this run re-exported
into the folder `51`'s backup pass had already opened today — `52`'s measured defect).

## The naming rule, and the four files

The **view** side of the family already files `<VOL>_validated_<subject>_network-<stamp>.html`
(`41`, `42`, `46`, `49`, `51`; `48`'s type-level pair included), so unification moves the
LISTS onto the views' stems, not the reverse — renaming a live quotable view (46's
`20261009_111337`, quotable on clean DROCAT `2fa5f7d`) would have retired bytes to move a word:

| was | is |
| --- | --- |
| `5thsLNv_LNd6_SMP227_validated_edgelist.csv` | **`MCNS_validated_5thsLNv_LNd6_SMP227_edgelist.csv`** |
| `BANC_unmatched22_validated_edgelist.csv` | **`BANC_validated_unmatched22_edgelist.csv`** |

Each list+view pair now greps under one stem. The predecessor list retired as its own act to
`archive/2026-10-10_superseded/174812/data/clock_validated_expanded/`, `git mv`, bytes
re-hashed against `git show HEAD:` first (`48c7cee2a3de…`, §3). The BANC list is a pure rename
in place (`git mv`, content `18d707609727…` unchanged) — `46` was NOT re-run, so its quotable
`20261009_111337` view stands untouched.

## The header route

`MCNS type -> MCNS bodyId -> settled FAFB type` — the route names THIS figure's spine (a
male-CNS type through its neurons to the letter `26` settles each on), so the role names are
this figure's own columns, not a borrowed BANC vocabulary: `46`'s last role reads `validated`
because that curation's outcomes include non-clock names and fragments, while every outcome
here IS a settled letter — each figure states its own basis. The sentence contains three names
and TWO arrows, so the route is 3 role nodes / 2 edges / 2 CSV rows, the list's first rows in
the sentence's order, each hover carrying the class the hop stands for (10 + 10, re-measured
against the rendered payload — a legend may not point at ink the figure does not paint).

In `46`'s proven shape, ported rather than copied:

- **Placement**: one row `HEADER_DY` 130 px above the type band (`46`'s measured value,
  imported — same 45×20 node geometry), centred on the data nodes' own x span (centre_x 0.0
  here; the bands happen to be symmetric), spaced by its OWN measured pitch: labels 40.9 /
  49.8 / 63.1 px at fontSize 8 → pitch 70.45 px = widest adjacent pair + 14 px air (`49`'s own
  lesson applied to itself).
- **Ink**: the style file's `edgeStyles` base `rgb(100,116,139)` → `#64748b`, the one colour in
  it no node group uses (gate refuses if that ever stops holding); the header's ARROWS carry
  the same line ink as every data edge — one painted style over all 22 — because the route's
  identity rides on its grey role nodes, as in `46`.
- **Gates grew to twelve**: gate 11 is `46`'s direction census ported (arrows counted by kind
  pair on the rendered payload — 10 `mcns_type→mcns_neuron` + 10 `mcns_neuron→fafb_type` + the
  header's 2 — refused if any class is drawn both ways, compared against the list's census, and
  then ENDPOINT for ENDPOINT, because a kind census cannot see one header arrow swapped with its
  own reverse); gate 12 is the header's own (list opens with the arrows in order, no role node
  in a data row, HEADER group both ends, role names and ink collide with no data label or hue,
  each hop stands for a drawn class).
- `46`'s retention rule came with it: the run now retires its OWN prior generation through
  `41.archive_prior_generations(dest_dir, view_base)`, so a re-render never leaves an older
  stamp of the same base live beside the new one, and the retiring generation's backup moves
  with it.

## Results

- `data/clock_validated_expanded/MCNS_validated_5thsLNv_LNd6_SMP227_edgelist.csv` —
  **22 edges / 19 nodes** (2 header + 10 type + 10 settled; 3 role nodes), 5,432 B,
  `sha256 35f8848bc65d…`. Data rows byte-stable in content: same ten neurons, same letters, same
  union-not-drawn hovers as the `023500` pass.
- `data/clock_validated_expanded/MCNS_validated_5thsLNv_LNd6_SMP227_network-20261010_180000.html`
  — 1,994,759 B, `sha256 d8d2fcc73016…`, offline. Browser gate: 19 nodes ≤0.5 px of authored,
  zoom 1.40 (the viewer's own fit), rendered box 61…1259 × 96…726 inside the 1320×822 canvas,
  **3 fills** (MCNS `#1f77b4`, FAFB `#ff7f0e`, HEADER `#64748b` — five groups' worth two passes
  ago), **one edge style over 22 edges**, fit ran.
- All data gates re-measured, unchanged: census 2/2/3/3, 9 claimed + 1 pooled, claims 204,
  letters in §0, the dropped set exactly `47`'s four `claim:valid only` rows.
- Retired: the `023500` view + its backup, by the run, to
  `archive/2026-10-10_superseded/175501/data/clock_validated_expanded/` — `8103fb444838…` /
  `754a1f5f48e6…`, both equal to `git show HEAD:` (the backup's digest moved from §2.28's
  `77029230998a…` because `51`'s backup pass re-exported it on 10-10; timestamps only, per
  that pass's record).
- `44` re-exported the new view's backup:
  `MCNS_validated_5thsLNv_LNd6_SMP227_network-20261010_180000-layout-bak.json` (16.1 kB),
  restore gate 19/19 nodes ≤0.5 px; `44 --dry-run` over the whole table still resolves 8/8
  families. Today's earlier backup manifest preserved as a sidecar.

## Decisions

- Lists move, views stand: the view shape is the family's convention and two of the four views
  are quotable on clean trees.
- `settled FAFB type`, not `validated FAFB type`: the role name states what decides the edge on
  THIS volume (`26`'s `settled_type`); `46` keeps its user's word for the BANC outcome.
- The header arrows share the data edges' line ink; only the role nodes are grey.

## How the view was LOOKED at (capture lesson)

The browser gate measures in **canvas** coordinates; the Net-Viz tab page offsets that canvas
323 px down (canvas page-y 323…1147, page scrollHeight 1236). A naive
`--window-size=1320,822` or `1600,1000` headless screenshot therefore cuts the letter band
while every in-canvas gate passes — two visual-judge rounds caught exactly that before the
third capture (window 1600×1250) framed the whole canvas. Any future "look at one of these
views" pass should size the window to the canvas's page offset first
(`document.getElementById('cy').getBoundingClientRect()`).

## Grade

**Working figure: DROCAT `d02369e`, `drocat_dirty: true`** — same tree as today's `51`/`52`/`53`
passes (a sibling session holds the modifications); none of it is on this figure's read path,
but §5 grades the tree, so this is quotable after DROCAT commits and the run repeats. The
predecessor `023500` generation remains **quotable** on `2fa5f7d` clean for the data claim it
made (the header route changes ink and rows, not the ten settlements).

## Next steps

- The user re-lays the header row out by hand, as with `46`'s (the route is placed minimally:
  legible, clear of the data, one line); `44`'s backup then carries the hand arrangement.
- If the remaining un-prefixed lists (`SMP227_validated_edgelist.csv` `41`'s,
  `CB4091_SMP217_validated_edgelist.csv` `42`'s, `SMP540_SMP217_validated_edgelist.csv` `51`'s,
  `5thsLNv_LNd6_double_claim_edgelist.csv` `47`'s) are to join the same convention, that is one
  more rename act per family — ask first; this pass only unified the two pairs the user named.

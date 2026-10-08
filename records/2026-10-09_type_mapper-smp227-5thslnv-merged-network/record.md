# 2026-10-09 — `49`: `41`'s SMP227 network and `47`'s double-claim network as ONE list and ONE view

**Question.** "Merge these two files and keep the current SMP227 layout. Merge the edge list and
visualization from the sources." The two cited files are the family's only two figures that draw a
male-CNS type *through its neurons* to FAFB clock letters at bodyId level:

| source | live generation | shape |
| --- | --- | --- |
| `41` SMP227 | `MCNS_validated_SMP227_network-20261007_173315.html` | 9 nodes / 12 edges, one settled letter per neuron, all edges one class |
| `47` `5thsLNv_LNd6` | `MCNS_validated_5thsLNv_LNd6_network-20261008_205900.html` | 7 nodes / 12 edges, each neuron drawn TWICE — claim solid, valid-but-not-claimed faint |

**Three decisions the user made before the build** (asked because each moves pixels or files): the
merged view keeps SMP227's layout **rule** rather than its literal coordinates (one shared row, so
SMP227's block shifts but does not rearrange); **both source views retire** with their backups; and
the merged list is `47`'s **eight-column** shape, not `41`'s three columns.

**Scripts.**

```
python analysis/49_smp227_5thslnv_merged_network.py --stamp 20261009_015500
python analysis/44_export_network_backups.py                     # the whole family set, now seven
```

**Versions.** `male-cns:v1.0` and `flywire_FAFB_v783`; DROCAT `287c630` with **`drocat_dirty: true`**
→ a working figure, not a quotable one (§5). The dirty set is three files of `src/comparison/`
(`comparison_analyzer`, `cross_dataset_type_mapper`, `metrics`) and was measured by module load, not
by reading a diff: this run loads 828 modules, `vispath` among them and none of the three. §5 does
not grade *which* files are dirty, so the word stays "working"; lifting it needs a re-render on a
clean tree, which is a decision rather than cleanup (the `48` lift of an hour ago was reverted for
exactly that reason).

## The merged graph: 16 nodes / 24 edges / 10 neurons

`SMP227_5thsLNv_LNd6_validated_edgelist.csv` (5,264 B, `58efde597634`, 24 edges) beside
`MCNS_validated_SMP227_5thsLNv_LNd6_network-20261009_015500.html` (1,992,728 B, `27631cc75c40`,
**offline**) with its `44` backup (14,913 B, `acf159eaeb8d`).

2 types + 10 neurons + 4 letters; 10 `type → neuron` edges + 10 claimed `neuron → letter` + 4
valid-but-not-claimed, every weight 1 so width stays schematic (`09`'s caveat, inherited).

**The arrangement, measured out of both source views first.** They already shared one convention —
`GAP_X` 90, `BAND_Y` 150, type on top, neurons on one row ordered by their letter, each letter at
the mean x of the neurons it claims — so the merge applies that rule to ten neurons rather than
inventing a layout:

```
row order        12254 13531 11901 14633 | 84060 100133 105297 42274 94735 124307
                 └── 5thsLNv_LNd6 ──────   └──────────── SMP227 ─────────────
letters (plate)  5th-LNv(-360)  LNd_CRY+_ITP+(-180)  s-CPDN3B(45)  s-CPDN3D(315)
types            5thsLNv_LNd6(-270,-150)            SMP227(180,-150)
```

SMP227's six neurons keep their left-to-right order and their 90 px pitch, and `s-CPDN3B` stays left
of `s-CPDN3D`: the block only shifts, from x −225…+225 to −45…+405. The letter order comes from
`user_data/clock_plate_row_order.csv` — curated data, not a code constant — and for these four
letters it coincides with `41`'s alphabetical ordering, which is why the shift is the only change.
Zoom solves to 1.0 and the browser measures 1.40 with the rendered box on 61…1259 × 187…635 inside
1320 × 822.

## What the merge makes visible, and what it deliberately does not fix

The two sources disagree about how much of the all-valid union to draw, and side by side that
asymmetry becomes a reader's question — so it is measured and published rather than levelled:

* `47`'s four neurons each have a second valid letter, and all four **are** drawn, faint;
* `41`'s SMP227 has four neurons carrying **five** further valid letters that are **not** drawn
  (`124307`/`42274`/`94735` are named `s-CPDN3C` beside the `s-CPDN3D` they settle on, `105297` is
  named `B;C;D`), and `s-CPDN3C` is not even a node of this figure.

Adding SMP227's faint edges would be a new claim neither source ever made, so the merge keeps each
source's reading and puts the whole union in every neuron's hover instead. The manifest's
`asymmetry_measured` carries both lists, and the first caveat says the figure may not be read as
"SMP227's neurons were each named once" (§9).

## Gates

1. **The merge is a union and nothing else.** Each population's `(source, target)` pairs are
   set-equal to its own filed list — 12 + 12 = 24, no edge invented, none dropped. Scoping that
   comparison needs the two node sets to be disjoint, so disjointness is gated first rather than
   assumed from the type names; a shared node would make "every merged edge is one source's edge"
   undecidable.
2. The ten neurons are exactly `26`'s rows for the two types (6 + 4), and no bodyId sits under both.
3. Every settlement is re-derived through `16.settled_type()` and agrees with `26` and `16`
   (`mapper_unique` ×2, `curated` ×8); the `5thsLNv_LNd6` half additionally carries `47`'s own
   four-way gate, imported rather than restated.
4. The faint class is exactly `47`'s four valid-but-not-claimed edges, and the asymmetry above is
   measured.
5. All four letters are §0 types, re-derived from the index.
6. `26`'s claim count re-measured at **204** after the derivation — 10 neurons here are 9 `claimed`
   + 1 `pooled` (`105297`), not a mapping reach (§9).
7. Every weight is 1 → width schematic.
8. No node boxes overlap, and **no two same-band labels touch**, measured per label in Chrome at the
   state's own `fontSize` — the letters sit at group means, so their gaps are not a constant pitch
   and the widest label alone cannot answer the question (`46`: a size check cannot see a label).
   Widest measured: `LNd_CRY+_ITP+` 62.1 px, `5thsLNv_LNd6` 52.9 px.
9. `41`'s payload and browser gates over the filed bytes: 16 nodes at the authored positions ≤0.5 px,
   the two imported hues at 0.6, 45×20 round-squares, and **exactly two painted edge styles in a
   4 faint / 20 solid split** at the style file's single base colour.

Per-edge styles are keyed by the **rendered endpoints**, not the list's row order — `47`'s lesson,
and this figure needs it more than either source because both halves of the row carry different
classes.

## Retirement, and what still reads the source lists

`41.archive_prior_generations()` moved both generations **with** their backups into one folder,
`archive/2026-10-09_superseded/015110/data/clock_validated_expanded/`, and each of the four archived
bytes was re-hashed against `git show HEAD:` and matches (`d700e3e0b3e2`, `4a6cbd2b5614`,
`25c7ee6c91f7`, `25b95d0b1e69`) — so the citations in `41`'s and `47`'s records still reach the bytes
they named.

**Both source edge LISTS stay live, and that was measured before the move, not assumed:** `45`'s
`smp227` and `double` deck blocks read them through `41.read_rows()` / `47.read_rows()`, and `48`
cross-checks its validation figure against the same two readers — none of the three reads a view.
Retiring the views therefore retires no evidence and breaks no consumer; the deck's pages 7-10 and
`48`'s validation figure are untouched and keep their own grades.

## `44`: the family went eight → seven

`FAMILIES` lost `MCNS_validated_SMP227_network` and `MCNS_validated_5thsLNv_LNd6_network` and gained
`MCNS_validated_SMP227_5thsLNv_LNd6_network` — replaced, not left beside its successor, because
`newest_view()` raises on a family with no live view and the `--dry-run` over all seven is the check.
All seven are restore-gated; the merged backup puts 16 nodes back ≤0.5 px **and** repaints the two
edge styles (`0.6` and `0.22`), so the double-claim reading is part of what a restore returns. The
six older backups changed digest in `timestamp`/`state.timestamp` only, verified per file against
`HEAD`.

The record folder is date-keyed, and this pass would have overwritten the eight-view manifest
written an hour earlier, so that manifest is preserved beside it as
`backup_manifest-20261009_001500-eight-views.json` and the folder's `record.md` carries both passes
(§7: a date-keyed folder holds one manifest).

## Looked at the output

Rendered through headless Chrome and read: the left block shows `5thsLNv_LNd6` fanning to its four
neurons and then to two letters with the faint diagonals crossing between them, the right block
shows `SMP227` fanning to six neurons and then to `s-CPDN3B` / `s-CPDN3D` with no faint edge, and the
legend reads `FAFB (4) · MCNS (12) · 16 nodes, 24 connections`. Nothing overlaps and both populations
read as one row rather than two figures glued together.

## `41` gained one optional parameter, byte-neutral for the existing figures

`measure_label_px(..., all_widths=False)` returns the whole `{label: px}` map when asked, because
`49`'s letters are not on a uniform pitch. The default keeps `46`/`47`/`48`'s call sites and bytes
unchanged. The probe's title regex had to become `[^<|]` rather than `[^<]` when the second map was
appended — a greedy match would have handed every existing caller a widest-label *text* of
`LNd_CRY%2B_ITP%2B|ALL:%5B%22…`, i.e. a checker disagreeing with a correct artifact.

## Superseded the same day: the names reversed, and the figure drawn from `settled_type` only

Two instructions followed this pass, both against these files. **The names ran `SMP227` first while
the page draws `5thsLNv_LNd6` first**, and `48`'s type-level sibling already used the other order, so
the deliverables were renamed 5thsLNv-first — `5thsLNv_LNd6_SMP227_validated_edgelist.csv` and
`MCNS_validated_5thsLNv_LNd6_SMP227_network-<stamp>.html`. **And the four faint edges went away**: the
user asked that `5thsLNv_LNd6`'s four neurons connect 2 → `5th-LNv` and 2 → `LNd_CRY+_ITP+`
*exclusively*, by `26`'s `settled_type`, so the merge now subtracts `47`'s own `claim:valid only`
rows and draws one letter edge per neuron for both halves. That removes the asymmetry this record
documents as its central finding — the `asymmetry_measured` field becomes `union_not_drawn`, and the
§9 warning survives but now reads the same way on both sides of the row: eight of the ten neurons are
still named by more letters than they are wired to, the union is in every hover, and `47`'s own list
and view remain filed as the figure that draws it.

This generation retired as one group — list (`58efde597634`), view (`27631cc75c40`) and backup
(`34d69259a7a2`) — into `archive/2026-10-09_superseded/023225/data/clock_validated_expanded/`, each
byte re-hashed against `git show HEAD:` and equal, so every digest cited above still reaches the
bytes it named. Its grade stays as measured: a working figure on `287c630` dirty. The successor
rendered on `2fa5f7d` **clean** and is quotable. See
`records/2026-10-09_type_mapper-5thslnv-smp227-merged-settlement-only/`.


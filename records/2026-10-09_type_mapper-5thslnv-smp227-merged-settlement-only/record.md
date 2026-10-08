# 2026-10-09 — `49` second pass: names reversed to match the sibling, and the figure drawn from `settled_type` only

**Question.** Two instructions against `49`'s merged list and view:

1. "Reverse the type order in the above file names to fit
   `MCNS_validated_5thsLNv_LNd6_SMP227_type_level_network-20261009_001500.html`."
2. "The `5thsLNv_LNd6` 4 neurons should have 2 connected to `5th-LNv` and 2 to `LNd*`,
   **exclusively**. You should reference the `settled_type` in `MCNS_validated_245.csv`."

**(1) was a name, and it exposed a real disagreement.** The merged pair ran `SMP227` first while the
page draws `5thsLNv_LNd6` first — plate order puts `5th-LNv`/`LNd_CRY+_ITP+` left of
`s-CPDN3B`/`s-CPDN3D` — and `48`'s type-level sibling already used the 5thsLNv-first order. Two
figures of one population pair therefore named their subjects in opposite orders. Fixed in the
deliverable names and in the viewer's own `graphName`; the script keeps its number and file name
(`analysis/49_…`), which is a producer name, not a deliverable one.

**(2) was a claim change, and it removed the figure's second edge class.** `47` exists to draw the
all-valid union, so the first merge pass carried its faint edges over and published the fact that
`41` had never drawn SMP227's — an asymmetry between the two halves. Drawing only what `26` settles
makes the halves agree: each of the ten neurons now has exactly one `neuron → letter` edge, and
`5thsLNv_LNd6` reads as 2 → `5th-LNv` and 2 → `LNd_CRY+_ITP+` with nothing else. The counts were
already 2/2 in `47` and in the table, so this is not a recount — it is dropping the four edges that
are not settlements.

**Scripts.**

```
python analysis/49_smp227_5thslnv_merged_network.py --stamp 20261009_023500
python analysis/44_export_network_backups.py                 # the whole family set, seven views
```

**Versions.** `male-cns:v1.0` and `flywire_FAFB_v783`; DROCAT `2fa5f7d`, **`drocat_dirty: false`** →
**quotable**, and earned rather than lifted: the sibling session's three `src/comparison/` files were
committed between the two passes, so this is a new render on a clean tree. The generation it replaces
(`20261009_015500`) was rendered on `287c630` dirty and stays a working figure in its own record.

## The deliverables

| | |
| --- | --- |
| `data/clock_validated_expanded/5thsLNv_LNd6_SMP227_validated_edgelist.csv` | 4,500 B, `48c7cee2a3de`, 20 edges / 16 nodes |
| `MCNS_validated_5thsLNv_LNd6_SMP227_network-20261009_023500.html` | 1,990,947 B, `8103fb444838`, offline |
| its `44` backup | 14,110 B, `77029230998a` |
| retired predecessor (list + view + backup, one group) | `archive/2026-10-09_superseded/023225/data/clock_validated_expanded/` — `58efde597634` / `27631cc75c40` / `34d69259a7a2`, each re-hashed against `git show HEAD:` and equal |

24 edges became 20: 10 `type → neuron` + 10 `neuron → letter`, one class, every edge the style file's
single base colour at its own opacity. Nodes, positions, hues and the row order are unchanged from the
first merge pass — `12254 13531 11901 14633 | 84060 100133 105297 42274 94735 124307`, letters at
−360 / −180 / 45 / 315, types at −270 and 180 — and the browser still measures 16 nodes at the
authored positions ≤0.5 px with the rendered box on 61…1259 × 187…635 inside 1320 × 822.

## Gates, and the one that enforces "exclusively"

1. **The merge is the union minus exactly the non-settlements.** Each population's pairs are still
   set-equal to its own filed list, and the subtraction is measured rather than typed: the dropped
   set must be `47`'s own `claim:valid only` rows, read out of its filed list —
   `11901→5th-LNv`, `12254→LNd_CRY+_ITP+`, `13531→LNd_CRY+_ITP+`, `14633→5th-LNv`. So the figure
   cannot quietly drop a *claim* to look tidier.
2. **`one_letter_edge_per_neuron_and_it_is_the_settled_one`** — every neuron has exactly one letter
   edge, and it equals `26`'s `settled_type`. Checked from the list **and** in the rendered payload:
   `edge_styles_for` now refuses a rendered `neuron → letter` edge whose letter is not the settled
   one, which is the same endpoint keying `47` needed (vispath reorders and may flip a pair), turned
   into the enforcement of the user's word.
3. **The census is re-measured, not agreed with**: 2 / 2 / 3 / 3 over
   `5th-LNv` / `LNd_CRY+_ITP+` / `s-CPDN3B` / `s-CPDN3D`. The user's expectation and the table's
   reading coincide, and the run would have stopped if they had not.
4. Settlements re-derived through `16.settled_type()` (`mapper_unique` ×2, `curated` ×8); the two
   populations' node sets gated disjoint; the ten ids are `26`'s rows for the two types; all four
   letters re-derived from §0; `26`'s claims re-measured at **204**; weights all 1 → width schematic.
5. Geometry unchanged: no node boxes overlap, and no two same-band labels touch, measured per label
   in Chrome (the letters sit at group means, so the gaps are not a uniform pitch).
6. The browser now measures **one** painted edge style over 20 edges, and the gate refuses any other
   split — with the faint class gone there is no second ink on the page to explain.

## What the figure no longer shows, and where it still is

`union_not_drawn` replaces the previous pass's `asymmetry_measured`, and its content changed
direction: the asymmetry is gone (both halves now draw settlements only), but **eight of the ten
neurons are validly named by more letters than they are wired to** — nine further relations in all
(`124307`/`42274`/`94735` also `s-CPDN3C`, `105297` by `B;C;D`, and each `5thsLNv_LNd6` neuron by the
letter it was not claimed for). `s-CPDN3C` is not even a node here. So the page must not be read as
the mapper's whole answer (§9), and three things keep that readable rather than merely asserted:
every neuron's full union rides in its hover with the words "further valid letter(s) NOT drawn
here", the dropped pairs are listed in the manifest, and **`47`'s own list and view stay filed** as
the figure that draws the union — this pass retired nothing of `47`'s, only `49`'s first generation.

## `44`, and the date-keyed folder again

Seven views, seven backups, all restore-gated; the merged entry is new (14,110 B, 16 nodes back
≤0.5 px) and the other six moved only in `timestamp`/`state.timestamp`, re-verified per file against
`git show HEAD:`. `FAMILIES` lost `MCNS_validated_SMP227_5thsLNv_LNd6_network` and gained the
reversed base — and the order matters: renaming the base before the old view had moved made
`newest_view()` raise `family … has no live view`, which is the check doing its job rather than a
defect. The previous pass's seven-view manifest is preserved beside this one as
`backup_manifest-20261009_021500-seven-views.json`, and the folder's `record.md` carries all three
passes.

## Looked at the output

Rendered through headless Chrome and read: `5thsLNv_LNd6` fans to four neurons and then two letters
with **no** faint diagonals — 12254/13531 into `5th-LNv`, 11901/14633 into `LNd_CRY+_ITP+` — and
`SMP227` fans to six neurons and three each into `s-CPDN3B`/`s-CPDN3D`, identically weighted in ink.
Legend `FAFB (4) · MCNS (12) · 16 nodes, 20 connections`. The two halves now read as one kind of
statement, which is what the instruction asked for.

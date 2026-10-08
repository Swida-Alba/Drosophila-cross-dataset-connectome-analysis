# 2026-10-09 — `48` split: TWO type-level figures, one per basis (validation / expansion)

**Question.** "Split the simple edge list to two files, with two visualizations. The last step
should be reverted. 1. `5thsLNv_LNd6` + `SMP227` (file name should include them, validation
session) 2. `CB4091` + `SMP217` (expansion)."

Two asks, and they pull in opposite directions on one axis, so both were executed literally:

- **The revert first** (`79ab800`): the clean-DROCAT re-render of yesterday's single figure
  (`20261009_001000`) was undone, restoring `MCNS_validated_type_level_network-20261008_235900.html`
  and its backup byte-identically from the `000557` archive folder that lifted commit had created —
  which the revert emptied, so no `2026-10-09_superseded/000557/` exists on disk or in `HEAD`.
  Lifting the grade of a generation that is about to be split again buys nothing, and the re-render
  had already been the only reason that generation existed.
- **Then the split**, which retires that same single generation for a real reason. `48` now writes
  two edge lists and two views, one per basis, and the names carry their subjects.

**Scripts.**

```
python analysis/48_mcns_type_level_network.py --stamp 20261009_001500
python analysis/44_export_network_backups.py          # the whole family set, now eight views
```

**Versions.** `male-cns:v1.0` and `flywire_FAFB_v783`; DROCAT `287c630`, **`drocat_dirty: false`** →
both figures are quotable (§5). This is not a grade lifted for a non-data reason: it is a new render
of a new derivation, and it happens to have landed on a clean tree.

## The two figures

**1. Validation session** — `MCNS_validated_5thsLNv_LNd6_SMP227_type_level_edgelist.csv`
(1,455 B, `000385d956c3`) / `…_network-20261009_001500.html` (1,978,895 B, `1df8826d34ee`, offline)
/ `44` backup (6,613 B, `6e2231c02f08`). 6 nodes / 4 edges / **10 neurons**, basis census
**9 `claimed` + 1 `pooled`**.

| MCNS type | FAFB letter | weight | bodyIds | how it settled |
| --- | --- | --- | --- | --- |
| `5thsLNv_LNd6` | `5th-LNv` | 2 | 12254, 13531 | `curated` ×2 (both letters named for all four) |
| `5thsLNv_LNd6` | `LNd_CRY+_ITP+` | 2 | 11901, 14633 | `curated` ×2 |
| `SMP227` | `s-CPDN3B` | 3 | 100133, 105297, 84060 | `mapper_unique` ×2 + `curated` ×1 |
| `SMP227` | `s-CPDN3D` | 3 | 124307, 42274, 94735 | `curated` ×3 |

**2. Expansion** — `MCNS_expansion_CB4091_SMP217_type_level_edgelist.csv` (1,066 B,
`7a67c685e570`) / `MCNS_expansion_CB4091_SMP217_type_level_network-20261009_001500.html`
(1,977,418 B, `8fa9c1109049`, offline) / `44` backup (5,794 B, `3e4c9f472293`). 5 nodes / 3 edges / **26 neurons**,
basis census **26 `route_added`** — every one of them a neuron no FAFB clock flow reaches at all.

| MCNS type | FAFB letter | weight | how it settled |
| --- | --- | --- | --- |
| `CB4091` | `s-CPDN3C` | 14 | `curated` ×14 — `24`'s window allocation |
| `CB4091` | `s-CPDN3D` | 6 | `curated` ×6 |
| `SMP217` | `s-CPDN3A` | 6 | `curated` ×6 |

10 + 26 = the 36 neurons the single list held, and the seven edges are the same seven pairs. **The
split moved no data** — it moved the *claim structure* from the hover into the file names, which is
what the user asked for and what the `one_basis_per_figure` gate now enforces.

## What the split changed in the code, beyond a loop

`48` is now a `POPULATIONS` tuple (`key`, `label`, `subjects`, expected row counts, the three file
names, the working-render tag, and the **basis** each figure is allowed to draw) and `main()` runs
`build_figure()` per population with `--only validation,expansion` to select. One record, one
manifest, with a `figures` entry per figure — because a date-keyed folder holds one manifest and two
runs on two topics is how one of them gets un-documented (§7).

**The ink law had to change, and this is the one place the split altered a pixel.** The single
figure authored `5 px × weight / max(weight)` — an anchor *inside* the figure. Split, that becomes a
false statement: the validation figure's max weight is 3, so its 3-neuron edge would paint 5 px and
be **thicker** than the expansion figure's 14-neuron edge at 5 px. Two figures that share a
vocabulary and sit in one folder must share a scale, so the law is now absolute:

```
width = PX_PER_NEURON × weight,  PX_PER_NEURON = 0.35
```

Measured as painted: validation 2 → 0.7 px, 3 → 1.05 px; expansion 6 → 2.1 px, 14 → 4.9 px. The
proportionality gate re-measures ink against count in each figure (1.50 for 1.50, and 2.333 for
2.333), and the maximum ink is 4.9 px — under the style file's own `edgeWidth: 3` for the largest
edge, which is the honest cost of a shared absolute scale. The renderer's own scales remain unused
for the reason recorded yesterday (`updateEdgeWidths`, vispath.py:11088-11097, maps **the data's own
min and max** onto `[0.2 × edgeWidth, edgeWidth]` for every non-log method, so linear paints rank,
not count): measured again on these two populations, `linear` would paint the validation pair's 2 as
0.6 and its 3 as 3.0 — a 5× ink step for a 1.5× count step — and the expansion pair's 6 as 0.6
against 14 as 3.0.

## Gates (both figures, each on its own rows)

1. **The population is `26`'s**: each subject's row count equals the table's (4 + 6, and 20 + 6),
   every row re-derived through `16.settled_type()`, and no bodyId appears under two subjects.
2. **Cross-checked against the bodyId-level lists, not just the table**: `SMP227`'s 3/3 read back
   from `41.read_rows()`, `5thsLNv_LNd6`'s 2/2 from `47.read_rows()`, the 14/6/6 from `42`'s filed
   edge list — the figures and the networks are one derivation.
3. **One basis per figure** — new: the validation figure's rows are all `claimed`/`pooled` and the
   expansion figure's are all `route_added`, and a row of the other class stops the run. This is the
   gate the split exists to make possible; in the single list the distinction could only live in a
   hover.
4. **§9 holds**: weights equal the distinct neuron counts, weights sum to the figure's neuron total
   (10, 26), and `26`'s claim count is re-measured at **204** after the derivation.
5. Both letter sets are §0 types re-derived from the index; no label is both a male-CNS type and a
   FAFB letter (vispath paints a node's id as its label, so a shared string would merge nodes).
6. **The ink is the claim**: widths are not all 1, each authored width is gated to the painted
   bypass within 0.05 px keyed by **rendered endpoints**, monotone in weight, and the ratio check
   above.
7. **Geometry**: no two node boxes overlap, and `label_clearance_hits()` finds no pair of edge-label
   midpoints within 20 px on both axes (the 40 px stagger is why the two crossing edges of the
   single figure no longer print on one another — and here the expansion figure's `CB4091` fan has
   no crossing at all, while the validation figure's two fans are separated by the pitch).
8. `41`'s payload and browser gates over the filed bytes: 6 and 5 nodes at the authored positions
   ≤0.5 px, the two imported hues at 0.6, 45×20 round-squares, one edge colour class, the rendered
   box inside the 1320×822 canvas (zoom 2.26 / 3.18), 0 external references.

## Looked at the output

Both views were re-rendered through headless Chrome at a full-page window and read. The validation
figure shows four hairline edges with `2 2 3 3` printed at their midpoints, no collision; the
expansion figure's `14` is visibly the thickest ink on the page and its two `6`s are clearly
lighter, which is the shared-scale claim surviving into what a reader sees. The thinness of the
2-neuron edges is the cost of the absolute law and is stated in the caveats rather than hidden by a
per-figure anchor.

**Determinism, proved without re-drawing.** Both lists were rebuilt from scratch in a probe
(`read_rows(pop)` → `build_edges(...)` → the same `to_csv(index=False, lineterminator="\n")` the run
writes) and compared to the filed bytes: equal for both figures. A re-run of `48` was deliberately
NOT used to show this, because a new stamp would archive a generation the user has already looked at
— grade is a property of the render, so a reproducibility check moves no pixels (§7).

## Retirement, and what `44` now covers

The single generation moved by `git mv -f` into **one** folder before the run:
`archive/2026-10-09_superseded/010240/data/clock_validated_expanded/` — the CSV
(`383d5e390331`), the view (`c639f741e6f0`) and its backup (`26ef1686e8a0`) — and each archived byte
was re-hashed against `git show HEAD:` and matches, so yesterday's record citation still reaches
exactly the bytes it cited. `48`'s own `superseded` lists are empty because the move was done
explicitly, with history, rather than by the run.

`44.FAMILIES` lost `MCNS_validated_type_level_network` and gained both new bases, so the set is
**eight views / eight backups**, all restore-gated. The two new ones are the figures whose backup
must put back the *claim*, not only the arrangement: `edgeGeometry` came back with 4 and 3 authored
widths within 0.05 px (0.7/0.7/1.05/1.05 and 4.9/2.1/2.1). The six older backups changed digest for
the measured reason only — `timestamp` and `state.timestamp` — verified per file against `HEAD`.

## Style source, re-measured because the file is dirty in this worktree

`figures/type_mapper-mapping_graph-20261003_230026-layout-bak.json` is still modified by a sibling
session (working `1eacbe776ad4` against `HEAD` `0ad6a2c9b7f9`) and was deliberately **not** staged.
Measured again for this run: the difference is exactly `globalStyles.spacingY` (4.2857 → 7.7143),
`zoom`/`pan`, and 26 `nodeGeometry` entries that gained hand-set borders. `48` reads none of those —
the eight imported `globalStyles` keys, `groupDefaults`, `edgeStyles`, `colors` and all 103
`positions` are **equal to `HEAD`** — so the shipped figures remain reproducible from the committed
style file.

## Caveats published in the manifest

- The weight is a neuron count, so unlike `41`/`42`/`46`/`47` the link width carries a quantity —
  authored proportionally and gated per edge, because the renderer's own scales do not.
- **The two figures are not to be summed as mapping reach**: 10 neurons (9 claimed + 1 pooled) on
  one side, 26 that no FAFB clock flow reaches on the other; `26` claims 204 male-CNS neurons
  overall (§9).
- Type level still hides what `47` exists to show: all four `5thsLNv_LNd6` neurons are named by both
  letters, and three of `SMP227`'s by `s-CPDN3C` and `s-CPDN3D`. Each figure draws the settlement.
- Within a figure every edge shares one basis — that is what the split buys — so a crop of either
  figure cannot be read as the other's evidence.

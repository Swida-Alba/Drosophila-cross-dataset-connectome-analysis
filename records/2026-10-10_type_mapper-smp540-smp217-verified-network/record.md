# 2026-10-10 — `51`: BANC's two no-flow settlements (`SMP540 → DN1pD`, `SMP217 → s-CPDN3A`) in one list and one view

**Script:** `analysis/51_smp540_smp217_verified_network.py` — renamed by `git mv` from
`51_smp540_verified_network.py`, because the file's name is a claim about its population and the
population gained a second subject. **Datasets:** `banc_v888` (the rows, the index),
`flywire_FAFB_v783` (§0's letter check), `male-cns:v1.0` untouched. **DROCAT:** `d02369e`,
**`drocat_dirty: true`** — a sibling session has the toolkit's tree modified, so this is a working
figure, not a quotable one (§5). **Nothing was rendered through the profile pipeline**; the only
toolkit call is `visualize_network()`, which draws a graph from the list this script derives.

**The user's request:** *"add SMP217 of BANC to the edge list, as SMP217 -> s-CPDN3A, without bodyId
nodes, based on `BANC_validated_198.csv`. and update the visualization, keeping the existed SMP540
layout."* Three decisions came back from the questions this raised: **name both subjects** (not the
SMP540 file with a second population inside it), **weight 6 and let the ink carry it** (not a
schematic width standing for six neurons), and — for the deck, recorded in `52`'s own pass — the six
neurons get per-neuron rows as well as the group row.

## The figure's shape

```
SMP540  → 720575941461367507 → DN1pD          weights 1, 1        (row y = 0)
SMP217 ─────────────────────────▶ s-CPDN3A    weight 6             (row y = 130)
BANC    → BANC                  → FAFB        BANC       → FAFB
```

Three edges, five nodes, `42`'s eight columns. **Neither route has a `mapped FAFB type` node**:
`fafb_mapped_type` is empty on all seven rows — `32` measured all 42 FAFB→BANC clock pairs and all 77
curated dispositions for SMP540, and `16` publishes the six SMP217 as `not_mapped` — so a left-hand
hop would name ink the figure does not draw (`46`'s gate-12 rule, applied in the other direction).
SMP217's row leaves the **middle column empty**, which is the layout saying in its own shape what the
hover says in words: this route draws no neurons, only a name settling on a letter.

## What SMP217 is, and what it is not

`BANC_validated_198.csv` holds six rows of type `SMP217`: `Sub Class == DN3`, empty `Class`,
`mapper_status = not_mapped`, `fafb_mapped_type` empty, `match_annotation` empty,
`custom_annotation = settled_type = s-CPDN3A`. They are exactly the table's `not_mapped` class, which
is gated **both ways** so a seventh no-flow neuron cannot join the group by silently changing status.
`16`'s roster is compared **column for column** over the eight shared columns, and `31`'s tier
`t2 "unmapped (SMP217)" = 6` is not quoted but **re-derived** — its rule
(`Sub Class == 'DN3' AND fafb_mapped_type == ''`) is run against `16`'s roster and must return these
same six ids. The ids themselves go into the edge's `edge info` cell and the manifest, because a
count is not an identity.

**This subject has no instrument and no grade.** `33`'s map-back run exists for SMP540 because one was
made for it; nothing comparable was ever run for the six SMP217, whose settlement rests on the
curator's eye alone. That is written into the edge's `edge info` (`NO INSTRUMENT AND NO GRADE — unlike
SMP540, no 33-style map-back run exists for these`) and into `manifest.grade.smp217`, because two
arrows of one figure otherwise read as two equally-evidenced hops. BANC's claims re-measured at
**182** after the derivation, so neither route moves a claim (§9).

A coincidence worth naming before a reader mis-reads it: **male-CNS has an `SMP217 → s-CPDN3A` group
of six neurons too** (`42`, `45`'s route pages, `52`'s page 11), and those six arrived through `24`'s
window rule. Same name, same letter, same count, different volume and different evidence.

## The ink now carries a number

Weights are `1, 1, 6` — the neurons each edge stands for — and the widths are **authored** as a
cytoscape style bypass at `48.PX_PER_NEURON = 0.35` px per neuron, imported rather than retyped so
one ink law covers three figures of this dataset. Painted and re-measured in headless Chrome:
`1 → 0.35 px`, `6 → 2.1 px`, ink ratio 6.00 against a count ratio of 6.00 (tolerance 2 %), and
`44`'s restore gate brought **all three authored widths back within 0.05 px** from the exported state
alone. This replaces the previous generation's caveat "every weight is 1, so link width is
schematic", which is the sentence that had to be deleted rather than annotated.

The law is absolute, not per-figure: `48`'s recorded lesson is that a max-normalised width would
paint this 6-neuron edge the same thickness as a 14-neuron edge in another file.

## "Keeping the existing SMP540 layout", measured

`44`'s backup restores the old arrangement, so the claim had to be about positions, not
intent. Measured label widths: `SMP540` 30.7 px, `720575941461367507` 80.1, `DN1pD` 26.2, `SMP217`
30.7, `s-CPDN3A` 39.1. The pitch is the widest adjacent pair plus 22 px of air, and the run refuses
if adding the second subject widens the first row's pitch — it did not (102.1 px either way, since
the 18-digit id still dominates). The three SMP540 positions in the new view were then read back out
of the **retired** predecessor's baked state and are equal: `(-102.1, 0)`, `(0, 0)`, `(102.1, 0)`.
The new pair sits at `(-102.1, 130)` and `(102.1, 130)`, i.e. in the same two columns, one row down.
`46.overlap_report` and `49.label_clearance` — both imported — are what make a second row safe.

## The rename, and what retired with it

`41.archive_prior_generations()` keys on the view's own base, so a rename leaves the whole predecessor
live beside the new generation. The run therefore **refuses** while any of the three old files sits in
`data/clock_validated_expanded/`, and they were retired as their own act first:
`SMP540_validated_edgelist.csv`, `BANC_validated_SMP540_network-20261009_203313.html` and its
`-layout-bak.json` → `archive/2026-10-10_superseded/132457/data/clock_validated_expanded/`, each one
hashed against `git show HEAD:` **before** the move and equal (`6e9b091932aa`, `b4d40f872826`,
`993faec978e8`), so the archive holds bytes and not a silent edit (§3). `44.FAMILIES` now names
`BANC_validated_SMP540_SMP217_network`, and `44 --view SMP540_SMP217` wrote the new backup
(`5.9 kB`) and passed its restore gate.

## Two defects the writing found, both in the checker

* `itertuples` renames a column that is not a valid identifier to a **positional** alias, so
  `getattr(r, "Sub_Class")` raises `AttributeError` on a CSV whose header says `Sub Class`. `41`
  already records the namedtuple half of this trap; this is the other half — the attribute does not
  exist at all. The rows are read as plain records now, where the key is the column name exactly as
  the file spells it.
* A gate that fires on a correct artifact: the index's empty `Class` cell is `None`, and `str(None)`
  is `'None'`, so the comparison against `35`'s published empty string refused a figure that was
  entirely consistent. Fixed in the checker (`pd.isna` reads a missing value as `""`, which is what
  both published tables write), not in the data — §7's rule that the next author would otherwise fix
  the artifact.

## Outputs

| artifact | measure |
| --- | --- |
| `data/clock_validated_expanded/SMP540_SMP217_validated_edgelist.csv` | 3 edges / 5 nodes, sha256 `df46449d9b5b` |
| `data/clock_validated_expanded/BANC_validated_SMP540_SMP217_network-20261010_132550.html` | 1.98 MB, offline, sha256 `285d4a91ad94` |
| `…-layout-bak.json` (written by `44`) | 5.9 kB, 5 nodes restored ≤ 0.5 px, 3 widths ≤ 0.05 px |
| `data/raw/network_scenes/plot-network_smp540-smp217-verified_20261010_132550/` | the working render, git-ignored |
| `archive/2026-10-10_superseded/132457/data/clock_validated_expanded/` | the retired SMP540 generation, 3 files |

Browser gate: 5 nodes at the authored positions, zoom 4.62, canvas 1320x822, rendered box
85..1235 x 65..757, fit ran, one shape (`round-rectangle`), two fills (`rgb(44,160,44)` BANC,
`rgb(255,127,14)` FAFB) at 0.6, one edge colour (`rgb(100,116,139)`), 156 kB painted.

## Grade

`drocat_dirty: true` on `d02369e`: a sibling session has the toolkit modified. None of the dirty set
is on this path — the figure reads two published CSVs, one index, and one style JSON, then calls
`visualize_network()` — but §5 grades the tree rather than the diff, so this is a working figure
until DROCAT commits and the run is repeated. Its predecessor was graded the same way on `2fa5f7d`.

## Next

* The deck half of the request — BANC's SMP217 as a new group of `52`'s gallery — is a separate pass
  with its own record, because it re-renders scenes rather than drawing a graph.
* Nothing in this figure is quoted in the article text yet; the list is the citable object and the
  view is its rendering.

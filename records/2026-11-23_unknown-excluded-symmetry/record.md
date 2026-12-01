# Symmetry with unknown-side edges excluded, and the Figure 2 / S1 deck update

Generated 2026-11-23 from DROCAT `8a0a56dc` (clean; see `provenance.json`).
Follow-up to the full-dataset symmetry figures (`322`/`323`) and the MCNS
decline diagnosis.

## Definition

The published symmetry score is `n_shared / n_type_edges`, with type edges
whose presynaptic bodyIds carry no soma side counted in the denominator as
non-shared. This variant uses

```
bilateral_edge_share_known_side = n_shared / (n_shared + n_left_only + n_right_only)
```

so unknown-only type edges leave the denominator. It is the bilateral share
**among side-annotated edges**; rows with no known-side edge are blank.

## Data

- `23_global_module_bilateral_edge_share_unknown_excluded.csv` — the four
  global modules (`optic`, `central_brain`, `VNC`, `GNG/SEZ`), 3,576 rows.
  `324` recomputes the module sweeps exactly as `289`; the all-edge share
  reproduces table `12` to 1.1e-16 and the edge/shared counts are identical.
- `24_full_dataset_bilateral_share_unknown_excluded.csv` — the full-dataset
  scope, 894 rows, derived from table `19`.

Key values at the end of each axis. Page 4 D/D′ in the **source deck** were the
seven-module `ALL` curves; the previous one-page deck had already moved them to
the full scope with unknown edges included (table `19`: t=3 0.492/0.485/0.340;
r=20 % 0.885/0.752/0.725). The new deck moves directly to the full-scope
known-side values, so that row changes scope and denominator together. The
four module rows change only the denominator.

| figure / panel | volume | old deck (unknown in denom.) | new (known-side) |
|---|---|---:|---:|
| pan D t=3 | FAFB / MCNS / BANC | 0.618 / 0.589 / 0.406 | 0.496 / 0.507 / 0.344 |
| pan D′ r=20 % | FAFB / MCNS / BANC | 0.940 / 0.957 / 0.659 | 0.894 / 0.960 / 0.727 |
| central D′ r=20 % | FAFB / MCNS / BANC | 0.929 / 0.741 / 0.669 | 0.935 / 0.956 / 0.671 |
| GNG/SEZ H′ r=20 % | FAFB / MCNS / BANC | 0.739 / 0.472 / 0.713 | 0.753 / 0.988 / 0.718 |
| VNC L′ r=20 % | MCNS / BANC | 0.567 / 0.795 | 0.920 / 0.796 |
| optic H′ r=20 % | FAFB / MCNS / BANC | 0.933 / 0.950 / 0.771 | 0.933 / 0.954 / 0.774 |

The MCNS pan and central curves now rise monotonically to the high-ratio end
instead of falling after their 2–3 % peak; the change is largest where the
unknown-only fraction was largest (MCNS GNG/SEZ and VNC).

## Figures

Five new copies, panels 1/2/4/5 identical to the baselines and only the
symmetry panels 3/6 re-rendered (normalized panel-hash gate):

- `fig1_pan_dataset_comparison_full_dataset_symmetry_unknown_excluded.{png,svg}`
- `fig1_user_selection_optic_unknown_excluded.{png,svg}`
- `fig1_user_selection_central_brain_unknown_excluded.{png,svg}`
- `fig1_user_selection_GNG-SEZ_unknown_excluded.{png,svg}`
- `fig1_user_selection_VNC_unknown_excluded.{png,svg}`

Producers `analysis/324_unknown_excluded_symmetry_figures.py`; the original
figures are untouched.

## Deck

`article-level/KRL-clock-connectome-A4-20261122_fig2-DD-full-symmetry.pptx`
was rebuilt to hold **two pages**: page 4 (Figure 2) and page 12 (Figure S1).
Ten symmetry panels were updated in place as native freeforms, using the same
marker/line fitting as `323` (old-value fit residual ≤ 0.91 EMU; 98 or 200
markers; two series on the VNC row):

- page 4: D/D′ full-dataset pan, H/H′ optic;
- page 12: D/D′ central brain, H/H′ GNG/SEZ, L/L′ VNC.

Axes positions, ticks, labels, panel letters, legends, schematics, coverage
pictures (3 on page 4, 8 on page 12) and all other shapes are hash-identical;
the only post-build change is the spine normalization below. Notes point at
the new SVGs; the page-4 D–D′ caption now says "among side-annotated edges",
and page 12 gains "Symmetry scores exclude unknown-side edges from the
denominator." Page numbers are frozen to 4 and 12. The source 1122 deck
sha256 is unchanged (`2af07faa…`); the previous one-page deck is archived at
`archive/2026-11-23_fig2-DD-full-symmetry-before-unknown-excluded/`.

### Revision — spine widths (`326`)

The first two-page build left the module-derived panels' spines at **0.489 pt**
while the Figure 2 B–D pan panels had the reference **0.75 pt**. `326` sets
both spines of every one of the 30 panels on pages 4 and 12 to 0.75 pt
(9,525 EMU): **48 spines changed** (page 4 F–H′: 12; page 12 all 18 panels:
36) and 12 were already 0.75 pt (page 4 B–D/B′–D′). Tick marks (0.4885 pt),
series lines (1.1165/1.117 pt), marker outlines and every non-spine shape are
unchanged (leaf + group-property hashes). Deck sha256 is now
`e989c130…`; the pre-fix two-page deck is archived at
`archive/2026-11-23_fig2-S1-known-side-before-spine-width/`.

## Verification

- Table 23: 3,576 rows, counts reconcile, known-side shares in [0, 1], the
  all-edge share reproduces table 12.
- Table 24: 894 rows, counts reconcile.
- Each new SVG: panels 1/2/4/5 match its baseline after normalizing marker
  and clip ids; panels 3/6 differ.
- Deck: 2 slides, 3/8 pictures, page numbers 4/12, all ten panel series
  decode to the new tables within 2 EMU, no NaN.
- Spine revision: 60 spines on 30 panels all read 0.75 pt; 48 changed from
  0.489 pt; ticks remain 0.4885 pt and series lines 1.1165/1.117 pt.
- Rendered through LibreOffice and inspected (page 4 and page 12); page-4
  pixel diff versus the source is confined to the D/D′, H/H′ plot areas and
  the caption line.

## Caveats

1. The known-side share is **conditional on side annotation**. MCNS still
   has 16,964 typed neurons without `somaSide` (29 % of VNC, 44 % of GNG,
   10 % of central, 6 % of optic), so the new curves describe the annotated
   subset, not the whole circuit.
2. At high ratio thresholds the known-side denominator can be small: GNG/SEZ
   MCNS at r = 20 % has 86 known-side edges (85 shared, 1 left-only) and 94
   unknown-only edges excluded, hence the 0.988 value. Quote `n_shared +
   n_left_only + n_right_only` with any extreme.
3. VNC has no FAFB row; table 23 carries NaN for FAFB/VNC and the plots omit
   the series.
4. Pan D/D′ remain **full-volume** (MCNS/BANC include VNC), not brain-only;
   the F–H′ optic row remains the optic module. The metric difference across
   rows is intentional.
5. The figures keep the axis label "symmetry score"; the definition is
   carried by the `_unknown_excluded` filenames, this record, the lane README
   and the deck captions. The figures are new copies; the originals are
   untouched.
6. BANC's full pair table drops edges with an endpoint outside its index, so
   BANC values remain lower bounds.

## Files

- `analysis/324_unknown_excluded_symmetry_figures.py`,
  `run_manifest_324.json`
- `analysis/325_update_fig2_s1_unknown_excluded_deck.py`,
  `run_manifest_325.json`
- `analysis/326_fix_deck_spine_widths.py`, `run_manifest_326.json`
- tables `23`, `24`; five SVG/PNG pairs under
  `data/global_module_compartments/figures/`
- updated deck (2 pages, sha `e989c130…`); archived decks at
  `archive/2026-11-23_fig2-DD-full-symmetry-before-unknown-excluded/`
  (one page) and
  `archive/2026-11-23_fig2-S1-known-side-before-spine-width/` (two pages,
  pre-spine-fix)
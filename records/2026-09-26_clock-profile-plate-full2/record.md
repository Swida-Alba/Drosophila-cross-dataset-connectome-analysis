# 2026-09-26 — clock profile plate, revision full2

**What changed from full1, on request:** `neuron_alpha` 1.0 → **0.5**; the scene
back on the **tab's default brain mesh** (`brain_mesh='native'`, `ui/config.py:539`,
with `vnc_mesh=False` and `mesh_roi=[]` as the tab ships them); the four
`5thsLNv_LNd6` male-CNS neurons **curated** out of the mapper's double-claim; and
the crop switched from square padding to a **minimal content box**.

**Scripts:** `03` (groups + curated assignment + evidence gate) → `04` (renders)
→ `05` (crop + deck).

## Curated assignment, and the evidence that backs it

`user_data/mcns_5thsLNv_LNd6_assignment.csv` assigns **12254 + 13531 → 5th-LNv**
and **11901 + 14633 → LNd_CRY+_ITP+**, resting on
`data/raw/profiling/profiling_MCNS_5thsLNv_LNd6_20260924_170711/` (male-cns:v1.0,
4 bodyId profiles, generated 2026-09-24 17:07:11, copied in and force-added as
cited evidence — 42 files, 7.2 MB).

`03` does not take the assignment on trust: it scores all three ways to pair four
ids by within-pair similarity and **refuses to apply it unless the curated pairing
is the best** under every metric. It is:

| Metric | curated `11901/14633 + 12254/13531` | `11901/12254 + 13531/14633` | `11901/13531 + 12254/14633` |
| --- | --- | --- | --- |
| jaccard | **1.3867** | 1.3205 | 1.3191 |
| weighted_jaccard | **1.4436** | 1.3169 | 1.2759 |
| cosine | **1.9202** | 1.8878 | 1.8559 |

Each curated pair is one R and one L (`11901_R/14633_L`, `12254_R/13531_L`), i.e.
homologous halves; the two rejected partitions pair same-side cells.

**Still open:** male-CNS rows now place **207** cells for a 204-neuron claim set.
The 4 reassigned ids are fixed, but `42274 / 94735 / 124307` remain claimed by
both `s-CPDN3C` and `s-CPDN3D` and are **not** in the assignment file. BANC's 198
are disjoint.

## Measured run (04)

| Column | Layers | Neurons | `plot_neurons` | export | cells |
| --- | --- | --- | --- | --- | --- |
| FAFB | 21 | 242 | 123.3 s | 38.6 s | 21/21 |
| MCNS | 21 | 207 | 48.5 s | 38.5 s | 21/21 |
| BANC | 21 | 198 | 206.5 s | 42.1 s | 21/21 |

630 neurons, 63 profiles, **497 s** total. Cells are 3200×1800 with the native
outline present; the clip gate passed on all 63.

## Crop, and what inspecting it changed

Per column, one shared minimal content box (`_compute_unified_crop_bounds` +
12 px margin) → resampled to a common 1400 px width, so every cell in a column is
pixel-identical in size:

| Column | Cell px | Aspect | Crop box (row_min,row_max,col_min,col_max) |
| --- | --- | --- | --- |
| FAFB | 1400×697 | 2.009 | 557, 1217, 931, 2280 |
| MCNS | 1400×816 | 1.716 | 521, 1254, 964, 2239 |
| BANC | 1400×444 | 3.153 | 614, 1182, 710, 2554 |

The previous square padding is what wasted the vertical space: a square forced
every cell to its own longest side, so a 3.15:1 BANC profile sat in a 1:1 box and
more than half the row was white. Dropping the padding and deriving the slot from
the aspects gave **49.3 × 28.7 mm slots and 8 rows per slide** where the square
version needed 7 at 34 mm with dead air between rows. Deck: 3 slides
(8 + 8 + 5 rows), 210×297 mm, geometry gate clean.

**Two things only inspection caught.** The first preview canvas was shared across
slides, so slides overprinted and the labels read as garbled — a preview defect,
not a deck one; 05 now writes `figures/clock_profile_plate_s<n>.png` per slide.
And with the native mesh restored the honest reading is that **each column is
scaled to its own brain**, so neuron size across columns is comparable relative to
that brain, not in absolute terms — which is the usual convention for these
panels, but a caption must say it. The BANC column also reads visually small at
equal width, because its outline is the flattest of the three.

## Artifacts

Deliverables: `figures/clock_profile_plate.pptx` (3 slides, 8+8+5 rows) and
`figures/clock_profile_plate_s1..3.png`. This record holds `record.md`,
`plate_manifest.json` and `provenance.json`; the cells are at
`data/raw/skeleton_profiles/full2/` and the cropped intermediates at
`data/processed/plate_cells_full2/`, both ignored as regenerable.

**Superseded, archived not deleted:** full1's plate record and renders, the four
pilot stamps, and the 2026-09-10 mapping CSVs that the 09-26 run replaces →
`archive/2026-09-26_pre-full2/`, per §3.

## Caveats

`provenance.json` reads `drocat_dirty: true` as before, so this remains a working
figure until DROCAT commits and `03→04→05` are re-run (~9 min). Alpha 0.5 over a
pale outline keeps the neurons readable at plate size, but at print scale the
mesh's default opacity is the thing to adjust first (`--brain-mesh none`, or a
lower mesh alpha via `brain_mesh_color`) if the anatomy starts to wash out.

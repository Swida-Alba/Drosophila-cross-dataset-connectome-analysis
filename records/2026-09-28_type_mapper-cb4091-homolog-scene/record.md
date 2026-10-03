# 2026-09-28 — the CB4091 homolog-candidate scene, adopted into the MCNS TM VEV folder

**Asked for:** move `…/DROCAT_data/plot-3d_FAFB_CB1537_CB1789_etc5_20260928_223502/` into the
TM VEV MCNS folder, rename it
`plot-3d_FAFB_CB1537_CB1789_etc5_20260928_223502-CB4091_homolog_candidates`, and index it. (Its home changed on 2026-10-03 — see the last section.)

**Path at the time of this record** (git-ignored, indexed by this record + `scene_manifest.json`;
the folder moved again on 2026-10-03 — see the last section):

```
data/type_mapping/FAFB-to-MCNS/TM VEV/
    plot-3d_FAFB_CB1537_CB1789_etc5_20260928_223502-CB4091_homolog_candidates/
```

## What the scene is — from its own files, not from its name

A `VisualizeSkeleton` run on **`flywire_FAFB_v783`**, `saveas CB1537_CB1789_etc5`,
**7 layers / 44 neurons**, tube mode, `neuron_alpha 0.2`, `brain_mesh native`,
`legend_mode tree`, `freeze_view true`, exported by webdriver at scale 3, 22:35:02 on
2026-09-28. Layers and per-layer neuron counts, computed from
`CB1537_CB1789_etc5_neuron_info.csv` (which agrees with `parameters.txt` line for line):

| FAFB type | CB1537 | CB1789 | CB2021 | CB1379 | CB1798 | CB1508 | CB1749 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| neurons | 6 | 11 | 7 | 9 | 2 | 5 | 4 |

14 files, 11.9 MB (largest: the 8.2 MB page). Contents include the viewer page, a 546 KB PNG,
`exported_views/` (6), `parameters.txt`, `user_warning_notes.txt`, `viz_layer_info.csv`,
`visualization_manifest.json` and the tab's run guide.

## The name's claim is NOT supported by the type mapper — recorded so nobody cites it wrongly

The folder says *CB4091 homolog candidates*. Checked against the mapper and the clock matrix:

- `CB4091 → flywire_FAFB_v783` in mode `exact` returns **0 flows** — the mapper proposes
  nothing for CB4091 in that direction at all.
- The seven types themselves map (FAFB → male-CNS, `exact`) to **CB1379, CB1537, CB1789** —
  none of them to CB4091.
- In the 09-28 clock runs, MCNS `CB4091`'s primary source is **`s-CPDN3C`** (its
  `target_matches.csv` row in all four male-CNS cells), with 55 relatives rows and 20
  gap-fill dedup rows — a clock-side story, not this one.
- Six of the seven (all but `CB1789`) do appear among the **283 FAFB source types** those runs
  scanned — as sources for *other* targets, which is why they are in `target_matches` at all.

So the 7 layers are a **user-selected candidate set** (a similarity/homolog look), not a
mapper verdict. Cite it as "the candidate set I rendered", never as "what the type mapper
proposes for CB4091". If a mapper-verifiable candidate list is wanted, the route is
Find Homologs (`profile_comparator.py`'s `homologs_*` run folder), which publishes
`results/homolog_results.csv` with its own null test.

## Verified after the move

`os.replace` on the same volume (a rename — no copy, no extra disk): **14 files before = 14
after, file set identical**, and the folder's internal references still resolve —
`visualization_manifest.json → canonical_page = 'CB1537_CB1789_etc5.html'` present, run guide
present, `exported_views/` 6 entries. Only the **directory** was renamed, so the manifest's
`saveas`/`canonical_page` still name the inner files correctly — which is why the contents were
left untouched.

## Placement rule this introduces

`FAFB-to-MCNS/TM VEV/` now holds two filename shapes, stated in its README:
`type-map-validation_*` (the TM VEV runs, one per cell, each with its own `visualization/`) and
`plot-3d_*` (**adopted standalone scenes**, not part of any run). Neither `06` nor `11` globs
the second shape, so the 21-scenes-per-run invariant the auditor checks is unaffected —
verified: `11` still reports all 8 runs "already relocated, 0 dead links".

## Git policy

Ignored, not committed, per §3 as amended: `data/raw/*` covers it, `git status` shows no scene
files, and `scene_manifest.json` (per-file SHA-256 + the name-claim check) is the index. It is
small enough to commit (11.9 MB, largest 8.2 MB) if this scene ever becomes a cited figure —
that would be a deliberate `git add -f`, not a default.

## Where the scene lives now (2026-10-03)

The user asked for the CB* visualizations — the ones referred to in the allocation argument — to
sit beside the allocation evidence, so `analysis/25_pack_cpdn3_allocation.py::collect_scene()` moved
the folder into the pack. The name is unchanged; only the address moved:

```
data/processed/CB4091_SMP217_map_back_FAFB/
    scene_CB_homolog_candidates/
        plot-3d_FAFB_CB1537_CB1789_etc5_20260928_223502-CB4091_homolog_candidates/
```

**Re-verified at the new path:** the 14 per-file SHA-256 values recorded in `scene_manifest.json`
above still match — 14 in the manifest, 14 on disk, 14 hashes OK, 0 mismatches, 0 missing,
11,885,264 bytes. That is the point of hashing a moved folder rather than re-listing it: a move
changes the address, never the bytes, and a manifest that still verifies is proof nothing was
edited in transit.

`scene_manifest.json` now carries `dest_moved_on_2026-10-03_to` and a `dest_note` beside the
original `dest`, so the 09-28 record stays the authority on *what the scene is* while the pack
README is the authority on *where it is*. The 2026-09-28 "no analysis script owns it" line is
superseded by this: `25` owns the move, and `analysis/24` resolves the scene by
**basename glob under `data/`** (`SCENE_NAME = "plot-3d_*-CB4091_homolog_candidates"`, read with
`(be.PROJECT / "data").rglob(SCENE_NAME)`), which is why the move needed no change there: it reads
its own scene folder whichever address it sits at, and the path it prints is the live one.

The ignore rule differs from the one above — `data/processed/` is covered by §3's `data/*` rather
than `data/raw/*`. Same outcome: untracked, indexed by a manifest, and `git add -f` remains the
deliberate route if the scene ever becomes a cited figure.

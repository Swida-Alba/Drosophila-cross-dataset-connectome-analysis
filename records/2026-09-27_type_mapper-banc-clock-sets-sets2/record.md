# 2026-09-27 — BANC clock sets, stamp sets2 (adds the A ∪ B union)

**What changed from sets1:** one panel, requested by the user — **A ∪ B, the union of the
mapped and the natively annotated clock neurons, 207**. Panel order now reads as an
argument: A, B, **A ∪ B**, A ∩ B, B−A, A−B. Nothing about the sets or the export moved:
the membership CSV is still **207 rows, which is A∪B by construction**, so the new panel
is the same population the table already described, now drawn.

Command: `python analysis/08_banc_clock_sets_vs_mapped.py --stamp sets2`.

## The six sets

| Panel | n | proofread | Region |
| --- | --- | --- | --- |
| A — BANC native `Class=='circadian_neuron'` | 162 | 90.1 % | — |
| B — mapped from FAFB `circadian_clock` | 198 | 88.4 % | — |
| **A ∪ B — union** | **207** | 88.4 % | brain + both optic lobes |
| A ∩ B — both | 153 | 90.2 % | 135 central / 18 optic lobe |
| B − A — mapped only | 45 | 82.2 % | **45 central / 0 optic lobe** |
| A − B — native only | 9 | 88.9 % | 3 central / **6 optic lobe** |

Jaccard 0.739. 162 + 198 − 153 = 207, and the union panel is visibly the densest of the
six — it inherits A's optic-lobe fibres and B's central-brain mass.

**The finding is unchanged from sets1 and is the reason the union matters:** 19 of the 21
FAFB clock types map 100 % inside BANC's own class (all 152 of their claimed neurons),
while **s-CPDN3A (1 of 30) and s-CPDN3B (0 of 16) supply every one of the 45 mapped-only
neurons** — all with `cell_type == fafb_cell_type` and **no `Class` at all**, so they
exist in BANC only as FAFB-derived crosswalk entries. The 9 native-only are three
non-adopted flows (`APDN3→LMTe01` 4, `APDN3→LTe71` 1, `s-CPDN3C→CB3767` 2 — the 7
disclosure-only ids) plus two partial residues, one an `l-LNv` neuron whose
`fafb_cell_type` is empty and so unreachable by any bridge. That reconciles **207** (CSV
pool columns) − 198 = 9 against **205** (panel pool union) − 198 = 7.

## Measured

Renders: A 178.7 s, B 193.2 s, **A∪B 204.8 s**, A∩B 176.8 s, B−A 28.9 s, A−B 16.5 s. All
six panels 1841 × 589 px on one shared crop `[709, 604, 2550, 1193]`, clip gate clean on
all six. Parameters unchanged from the plate spec: `banc_v888`, tube, `brain_mesh='native'`,
`vnc_mesh=False`, `mesh_roi=[]`, outline `rgba(44,160,44,0.02)`, 1600×900 at scale 2,
`neuron_alpha=0.2`; one hue per set (union in `#393B79`), types in the CSV.

Read back from the saved deck: 3 pages, page 3 holds **6 pictures at 106.27 × 34 mm**
stacked from top 26 mm, each captioned with its set and count; **all six hash-match the
rendered panel files in order** (`A_native, B_mapped, A_or_B, A_and_B, B_only, A_only`),
and **page 1 is untouched — 63/63 pictures still hash-matching their plate cells**. Zero
overflowing shapes.

## Why this run went wrong once before it went right

The first sets2 attempt rendered all six panels in ~12 min and then **died at the last
step**: `figures/type_mapper-clock_profile_plate.pptx` had been deleted from the working
tree at 22:07 while it was rendering (PowerPoint held the deck open, pid 88071; the file
was gone, intact in git at `51109f3`). Restored byte-exact with `git restore`
(20,224,805 bytes) and re-run. Two consequences now handled:

- **`08` checks the deck exists before rendering.** It had spent 12 minutes of tube
  meshing to fail on a precondition testable at second zero; `07` already had that guard.
- **`08` replaces its own page instead of refusing**, so a panel-set change no longer
  forces a 05→07→08 rebuild. Deck order is therefore `05 → 07 → 08`, and `08` alone is
  safe to re-run.

**Operational hazard, unresolved:** with PowerPoint holding the deck open, a save from
that window overwrites whatever the scripts wrote, and the read-then-save cycle is the
likely cause of the disappearance. Close it without saving before re-running 07/08.

## Provenance

`provenance.json` reads **`6ea9952` with `drocat_dirty: true`** — DROCAT's head has moved
four times today (`f8c2005 → dcee2fb → e0b148b → 6ea9952`) while a sibling session edits
`mapping_validation.py`, `profile_comparator.py` and `morphology_comparison.py`. This
figure reads only the saved mapper exports and `datasets/banc_v888/…neuron_df.parquet`,
none of which those files touch, but §5 still makes it a working figure until DROCAT
commits.

## Superseded

`records/2026-09-27_type_mapper-banc-clock-sets-sets1/` (the five-panel build) moved to
`archive/2026-09-27_pre-sets2/records/`. Its panels under
`data/raw/skeleton_profiles/type_mapper-banc-sets-sets1/` stay on disk, untracked.

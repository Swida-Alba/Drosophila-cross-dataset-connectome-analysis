# 2026-09-27 — BANC's own circadian class vs the FAFB clock mapping (stamp sets1)

**Asked for:** visualize the sets compared in the transcript, under the plate's render
parameters, and export the per-neuron comparison (type, bodyId, membership).

## The two sets

- **A — BANC's own annotation:** `Class == 'circadian_neuron'` in
  `datasets/banc_v888/banc_v888_allneurons_neuron_df.parquet` → **162 neurons**. This is
  the only column where BANC states a clock identity: a scan of all 68 columns found
  "circadian" in `Class` (162) and `seed_01` (2 rows of `descending_circadian`, a
  different scheme). `cell_type` never says it.
- **B — the mapping's claim set:** **198** BANC bodyIds, taken from
  `data/processed/type_mapper-clock_profile_groups.json` (03, built with DROCAT's
  `flow_is_claimed`) — **not** from the mapping CSV's `target_body_ids`, whose union is
  **207**. §9's three-counts trap again.

| | n | proofread | region |
| --- | --- | --- | --- |
| A | 162 | 90.1 % | — |
| B | 198 | 88.4 % | — |
| A∩B | 153 | 90.2 % | 135 central brain / 18 optic lobe |
| B−A | 45 | 82.2 % | **45 central brain / 0 optic lobe** |
| A−B | 9 | 88.9 % | 3 central brain / **6 optic lobe** |

Jaccard **0.739**. Proofread share is 82–90 % across all five, so the disagreement is
not a tracing-quality artifact.

## The finding: the disagreement is two branches wide, not spread out

**19 of the 21 FAFB clock types map 100 % inside BANC's own class** — all 152 of their
claimed neurons are ones BANC independently calls circadian. The entire gap sits in
**s-CPDN3A (1 of 30) and s-CPDN3B (0 of 16)**, which together are exactly the 45 B−A
neurons. Those 45 all have `cell_type == fafb_cell_type` and **no `Class` at all**
(CB1791 20, CB1011 9, CB1770 5, CB3252 4, SMP229 4, CB1338 3): they exist in BANC only as
FAFB-derived crosswalk entries, so BANC's own functional annotation cannot include them.
The panels show it directly — B−A is a central-brain-only set with no optic-lobe fibres.

**A−B (9) is three non-adopted flows plus two partial residues**, and the CSV attributes
each one: `APDN3→LMTe01[mapped]` 4, `APDN3→LTe71[mapped]` 1, `s-CPDN3C→CB3767
[valid_split_evidence]` 2 — those 7 ids are precisely the "disclosure-only" gap the
archived claim-set record counts (205 − 198). The other two sit inside adopted flows: one
`l-LNv` neuron with an **empty `fafb_cell_type`** (no bridge row names it, so the mapper
structurally cannot reach it) and one `CB3508` neuron whose `fafb_cell_type` reads
`auto:CB2568`. That also reconciles the three totals: **207** CSV pool ids − 198 = 9,
**205** panel pool union − 198 = 7, difference = those two partial-row neurons.

Note the LMTe01/LTe71 pair is the same APDN3 split whose status moved
`valid_split_evidence → mapped` between the 09-10 and 09-26 exports: the flow was adopted
as a *status*, yet its neurons are still outside the claim set.

## Exported

- `records/2026-09-27_type_mapper-banc-clock-sets-sets1/banc_clock_set_membership.csv` —
  **207 rows** (A∪B), 13 columns: `bodyId`, `banc_type`, `banc_Class`, `banc_cell_type`,
  `fafb_cell_type`, `status`, `region`, `proofread`, `in_A_native_circadian`,
  `in_B_mapped_from_FAFB_clock`, `belonged_set`, `mapped_from_FAFB_clock_types`,
  `claiming_flows`.
- `banc_clock_set_summary.csv` — 44 rows of per-type counts across the sets.
- Five panels at `data/raw/skeleton_profiles/type_mapper-banc-sets-sets1/<SET>.png`
  (1841 × 589 px each, one shared crop `[709, 604, 2550, 1193]`, clip gate clean on all
  five), and **page 3** of `figures/type_mapper-clock_profile_plate.pptx` with
  `figures/type_mapper-clock_profile_plate_3.png` as its labelled preview.

Render parameters, unchanged from the plate spec (§7): `banc_v888`, tube,
`brain_mesh='native'`, `vnc_mesh=False`, `mesh_roi=[]`, BANC hue `rgba(44,160,44,0.02)`,
`skip_synapse=True`, 1600×900 at scale 2, `neuron_alpha=0.2` as on the population page.
Each panel is drawn in **one hue for the set**, not per type — the figure's job is the
set comparison, and per-neuron types are in the CSV. Timings: 211 s (A), 214 s (B),
175 s (A∩B), 29 s (B−A), 14.7 s (A−B).

Deck verified after the append: 3 pages; page 1 still **63/63 pictures hash-matching
their plate cells**; page 3's five pictures at 106.27 × 34 mm stacked from top 26 mm;
zero overflowing shapes.

## Two defects I hit and fixed in the script

- **The first preview had no labels at all.** 08's preview canvas pasted the panels but
  drew only the title — for a five-panel comparison that is unreviewable, so
  `draw_preview()` now draws each caption and is used by both the deck branch and
  `--no-page` (which writes `preview.png` beside the panels).
- **PIL's built-in bitmap font has no glyphs for `— ∩ −`** and silently substitutes them:
  `"A ∩ B — both"` came out `"A B∩B both"`. The deck's text boxes render Unicode fine, so
  only the canvas needs `ASCII_LABEL`. Caught by looking at the PNG, not by any check.

## Caveat

`provenance.json` reads `e0b148b` with **`drocat_dirty: true`** — DROCAT's head has moved
three times today (`f8c2005 → dcee2fb → e0b148b`) while a sibling session edits
`mapping_validation.py`, `profile_comparator.py` and `morphology_comparison.py`. This
figure reads only the mapper's saved exports and the BANC neuron table, neither of which
those files touch, but §5 still makes it a working figure until DROCAT commits.

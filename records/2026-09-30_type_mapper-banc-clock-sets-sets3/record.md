# 2026-09-30 — BANC clock sets, stamp sets3: four definitions, fourteen panels, grid layout

**Question.** Deck page 3 compared two definitions of BANC's clock population (its own `Class`
annotation vs the FAFB mapping's claims). The article now asks what BANC's *other* clock evidence
says, so the page carries four: **C** = `Sub Class == 'DN3'` (a BANC column), and **D** = the 14
conventional clock `type` names curated in `user_data/banc_clock_type_set.csv` (this repo's
curation, not a BANC label — AGENTS.md §0).

**Script / command.** `python analysis/08_banc_clock_sets_vs_mapped.py --stamp sets3`
(census pass with `--no-figures` first, then the render, then `--skip-render` — see Provenance).
**Dataset.** `banc_v888` (`datasets/banc_v888/banc_v888_allneurons_neuron_df.parquet`, 188,508 × 78);
claim set B from 03's `data/processed/type_mapper-clock_profile_groups.json`; flows attributed from
`mapping_flywire_FAFB_v783_banc_v888_20260928_005147.csv`.
**Parameters.** tube mode, `brain_mesh='native'`, `vnc_mesh=False`, `mesh_roi=[]`, outline
`rgba(44,160,44,0.02)`, 1600×900 at scale 2, `neuron_alpha=0.2`, one hue per set.

## The four axes

| Panel | n | definition kind | proofread | central / optic |
| --- | --- | --- | --- | --- |
| A — `Class == 'circadian_neuron'` | 162 | BANC annotation | 0.901 | 138 / 24 |
| B — mapped from FAFB `circadian_clock` | 198 | mapper claim set | 0.884 | 180 / 18 |
| **C — `Sub Class == 'DN3'`** | **133** | BANC column | 0.820 | 131 / 2 |
| **D — 14 curated clock names** | **64** | **curation** | **0.984** | 42 / 22 |
| A ∪ B | 207 | | 0.884 | 183 / 24 |
| **A ∪ B ∪ C** | **213** | | 0.883 | 189 / 24 |
| A ∩ B | 153 | | 0.902 | 135 / 18 |
| **A ∩ C** | **82** | | 0.817 | 80 / 2 |
| **B ∩ C** | **124** | | 0.823 | 122 / 2 |
| **A − D** | **98** | | 0.847 | 96 / 2 |
| B − A | 45 | | 0.822 | 45 / 0 |
| A − B | 9 | | 0.889 | 3 / 6 |
| **C − (A ∪ B)** | **6** | | 0.833 | 6 / 0 |
| **D − B** | **6** | | **1.000** | **0 / 6** |

Jaccard: A|B 0.7391, A|C 0.385, A|D 0.3951 (that last is 64/162 exactly, because D ⊆ A).
Three-set Venn: A∩B∩C 79, A∩B−C 74, A∩C−B 3, B∩C−A 45, A-only 6, **B-only-not-C 0**, C-only 6.

## What the page now says

1. **All 45 of B−A are DN3** — `(B−A) ⊆ C` measured True, 45 of 45, and all 45 have `Class` empty.
   The sets2 record left these 45 as neurons that "exist in BANC only as FAFB-derived crosswalk
   entries" (CB1791 20, CB1011 9, CB1770 5, CB3252 4, SMP229 4, CB1338 3). This run answers that:
   **BANC's own `Sub Class` places exactly those neurons in the DN3 clock lineage that its `Class`
   column leaves blank.** So the mapping's entire over-claim against BANC's annotation is one
   anatomical lineage, and the volume's own curation agrees with the mapping about it. `B ∩ C` (124)
   is the panel that carries this.
2. **The nine A−B neurons decompose cleanly**: 3 lie in C, 6 lie in D−B, and those two groups are
   disjoint (3 + 6 = 9). D−B is `LMTe01` 4 + `LTe71` 1 + `l-LNv` 1 — BANC's own names on the flows
   the mapper declined to adopt (the 09-28 nine-neuron record's disclosure-only cases). All 6 are
   optic-lobe and all 6 are proofread.
3. **D ⊆ A exactly** (D−A = 0), **D ∩ C = ∅**, and **D adds 0 to the union** (A∪B∪C∪D = 213). D is
   BANC's best-traced clock core (0.984 vs A's 0.901) and holds 22 of A's 24 optic-lobe neurons, so
   `A − D` (98) is 96 central / 2 optic: the classical names are the optic-lobe and DN1 nuclei, and
   what BANC *additionally* calls circadian is central-brain.
4. **C's 6 extras are one type**: all `SMP217` (`Sub Class` DN3, `Class` empty, hemilineage `SLPpl1`),
   a group neither BANC's annotation nor FAFB's clock population reaches — FAFB's §0 21 types contain
   no SMP217.
5. **Exact matching is load-bearing.** `Sub Class` values containing "DN3" are `DN3` 133 **and**
   `APDN3` 12: a `contains` match would have made C 145. D's list needed two spelling corrections
   against the data — BANC writes `DN1pA`/`DN1pB` (the requested `DN1p_A`/`DN1p_B` resolve to 0 rows)
   and has **no `LPN` type at all**, so its LPN lineage enters as `CB1215` (5) + `PV7c11` (2). The
   script asserts those two names still equal `Sub Class == 'LPN'` (measured 7 = 7) rather than
   trusting it, and refuses any curated name that resolves to zero neurons.

## Layout: the stack became a 2-column grid

Page 3 held 6 panels at 106.27 × 34 mm in one column, ending at 245 mm of a 287 mm floor with 51.9 mm
of empty left gutter (the panel was centred and its caption hung outside it). Fourteen panels through
that formula gives 21 mm rows — unreadable. `place()` now computes one grid: 2 columns of 90 mm,
captions **under** each panel, and page margins imported from `05` rather than retyped.

**Fourteen panels draw at 86.62 × 27.71 mm, bottom exactly 287.0 mm, `check_geometry` clean.** The
cliff is at 15: a 15th panel forces 8 rows and drops every panel to 23.0 mm, which is why `B ∩ D`
(58 of D's 64 — an 91 % copy of the D panel) is not on the page. `A ∩ D` (≡ D) and
`A ∪ B ∪ C ∪ D` (≡ A ∪ B ∪ C) are excluded for the same reason, now enforced by
`gate_panels`, which refuses any empty or duplicate membership before rendering.

**A defect this run caught in its own layout code.** The first `place()` charged the row gap for the
spaces *between* rows but never paid for the last row's caption: it planned 14 panels at 294 mm on a
287 mm floor. `overflows` refused the page after all 14 panels had rendered, so nothing wrong was
written; the fix is the `− CAPTION_H` term, and the record's numbers above are the corrected ones.
The same run is why `run_manifest.json` is now written immediately after the render loop — the abort
discarded the per-panel timings, which survive only in this record:

`A_native 198.8 s · B_mapped 197.4 · C_DN3 82.0 · D_curated 113.3 · A_or_B 211.5 · A_or_B_or_C 211.2 ·
A_and_B 183.0 · A_and_C 57.3 · B_and_C 77.6 · A_minus_D 76.7 · B_only 29.6 · A_only 14.9 ·
C_only 10.8 · D_not_mapped 14.5` — **1478.6 s ≈ 24.6 min for 14 panels over 1500 neuron-slots =
0.99 s/neuron**. The rate is not flat: the first two panels ran at ~1.2 s/neuron before DROCAT's
skeleton cache warmed, and C_DN3 (133 neurons) came in at 0.62. A cold re-render of this page should
be budgeted ≈ 25 min, not the 1.05 s/neuron that sets2's ladder suggested.

## Two silent defects fixed here

- **`belonged_set` mislabelled rows.** The old chain ended in a bare `else → "A_only_native"`, so the
  6 C-only neurons would have been published as "native only" while their own
  `in_A_native_circadian` said `False`. The column is now derived from the four booleans (`ABC`,
  `C`, `D`, …), and the run re-checks the three A/B counts sets2 published: **153 / 45 / 9,
  unchanged** ✓ (4 distinct A×B combinations now exist, the new one being "neither" = the 6 C-only).
- **Preview captions drew hollow boxes.** Pillow 11's `load_default()` is **Aileron Regular**, which
  has no glyph for `∪ ∩ − —` — all four render as one identical box (measured: identical glyph masks,
  SHA `f032cd4a5b`; DejaVuSans gives four distinct ones). The shipped `sets2` preview therefore
  printed **"A ∪ B" as "A □ B"**, visible in `figures/…_3.png` at (1289, 907) as a closed 5×7 box.
  `ASCII_LABEL`'s substitution map omitted `∪`, and the map is a per-symbol patch anyway. The canvas
  now asks a font whether two different operators actually draw differently and uses it only then
  (`caption_font` → DejaVuSans, `unicode_operators: true` in the manifest).

## Measured, on the crop invariance

All 14 raw profiles returned the identical `content_bbox (721, 616, 2538, 1181)` → one shared crop
`[709, 604, 2550, 1193]` → 1841 × 589 px per panel, clip gate clean on 14/14. That holds for a
9-neuron panel and a 213-neuron panel alike, because the box is the native BANC envelope drawn at
alpha 0.02, not the neurons: **no set on this page can change the crop or the panel aspect.**

## Provenance and quotability

`provenance.json` reads **DROCAT `df2e14e0`, `drocat_dirty: false`** — the compose pass. The
**pixels were rendered at `e5a3856`, also clean**; the single commit between them (`df2e14e`) adds 8
lines to `src/banc_public_data.py`/`src/fafb_utils.py` (a `temp_sibling` import) and touches nothing
on the skeleton-render path, so the two heads describe the same render. AGENTS.md §8's rule is to
read provenance per pass, never "HEAD certified", so this page is recorded as
**render `e5a3856` clean / compose `df2e14e` clean**.

That makes page 3 the **first render-derived artifact here whose own pixels sit on a committed
DROCAT tree** — but the *deck* is still not a quotable whole: pages 1–2 rest on the `full4` and
`pop1` renders made on dirty trees, and §8's trap is exactly that a clean compose does not certify
the pictures underneath. Grade the page, not the file.

## Deck read-back

4 pages now (page 4 is `analysis/13`, same day). Page 3: **14 pictures, each 86.62 × 27.71 mm, all
14 SHA-1-matching their panel PNGs in `SETS` order**, 15 text shapes, zero overflowing shapes.
**Pages 1 and 2 are byte-identical to HEAD** — page 1 still holds its 63 pictures unchanged, so the
append stayed additive.

## Superseded

`records/2026-09-27_type_mapper-banc-clock-sets-sets2/` → `archive/2026-09-30_pre-sets3/records/`
(`git mv`, one rename in history). Its panels, and sets1's, moved from
`data/raw/skeleton_profiles/` to `archive/2026-09-30_pre-sets3/data_raw/skeleton_profiles/` — §3's
newest-only rule, which the sets2 record had noted it was leaving unmet for sets1.

## Next

- Page 4 (`analysis/13_mcns_native_clock_sets.py`, stamp `mcns1`) has its own record.
- `AGENTS.md` §7 row 08 and §8 still describe six panels and the old reproducibility ladder;
  `records/README.md` needs the sets3 row. Both files carry another session's uncommitted edits, so
  those lines are deliberately left for a pass once that tree settles.
- If the article wants the DN3 story as a *claim*, the citable form is `B − A ⊆ C` with the 45 ids in
  `banc_clock_set_membership.csv` (`in_C_banc_subclass_DN3 == True and in_A_native_circadian == False`).

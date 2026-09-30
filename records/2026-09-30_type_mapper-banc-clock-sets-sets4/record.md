# 2026-09-30 — BANC clock sets, stamp sets4: page 3 re-cut to 10 panels around A ∪ C

**Question.** sets3 put fourteen panels on page 3. The user re-cut it: replace A∪B with **A∪C**,
drop **B∩C**, **A−D**, **C−(A∪B)**, **D−B**, and add **B−(A∪C)** and **(A∪C)−B** — i.e. make the page
argue from BANC's own two columns rather than from the mapping's unions.

**Script / command.** `analysis/08_banc_clock_sets_vs_mapped.py --stamp sets4`, run as census
(`--no-figures`) → render → `--skip-render`. **Dataset** `banc_v888`; claim set from 03's groups;
D from `user_data/banc_clock_type_set.csv`. Render parameters unchanged from sets3.

## Two of the five requested panels do not exist

Measured before implementing, and both are the same fact seen twice:

| asked for | measured |
| --- | --- |
| `A ∪ C` | **213 neurons — the identical set to `A ∪ B ∪ C`** (set equality True) |
| `B − (A ∪ C)` | **0 neurons — B ⊆ A ∪ C** |
| `(A ∪ C) − B` | **15** ✓ platable |

**B ⊆ A ∪ C** is the page's headline now: the mapper's 198 claims split 153 / 45 between BANC's own
`Class` and BANC's own `Sub Class == 'DN3'`, so nothing the mapping claims lies outside the volume's
two internal definitions. Decisions taken with the user: keep the label **A ∪ C** and drop the
triple union; leave the empty relation unplated and **state the inclusion on the page**.

`relations_not_plated()` now asserts both absences at run start and stops the run if either changes —
a caption announcing that `B − (A ∪ C)` is empty is only honest while it is empty.

## The page as shipped — 10 panels

`A 162 · B 198 · C 133 · D 64 · A∪C 213 · A∩B 153 · A∩C 82 · B−A 45 · A−B 9 · (A∪C)−B 15`

5 rows × 2 columns at **90.00 × 28.79 mm**, bottom 216.97 of 287 — dropping four panels made the
remaining ones **larger** than sets3's (27.71 mm), because 10 panels stay width-bound at the 90 mm
column while 14 were height-bound. Clip gate clean on 10/10; one shared crop
`[709, 604, 2550, 1193]` again, which re-confirms that the box is the BANC envelope and no set can
move it.

`(A ∪ C) − B` = 15 = (A−B) 9 ⊔ (C−B) 9 minus their 3-neuron overlap. By type: `SMP217` 6, `LMTe01` 4,
`CB3767` 2, `LTe71` 1, `l-LNv` 1, `CB3508` 1 — the disclosure-flow APDN3 group, the six neurons only
the DN3 lineage sees, and the two partial-claim residues. 9 central / 6 optic, proofread 0.867.

## New export: BANC's own annotations for the 213

`banc_native_annotations.csv` — **213 rows**, `banc_type` / `banc_Sub_Class` / `banc_Class` plus
region, proofread and the in-A / in-C flags, sorted by Sub Class so each lineage block reads
together. Derived from the same in-memory table as the membership CSV, so the two cannot disagree
about membership. Its partition:

| Sub Class | n | of these, no `Class` at all |
| --- | --- | --- |
| DN3 | 133 | **51** |
| DN1p | 27 | 0 |
| *(none)* | 18 | 0 |
| APDN3 | 12 | 0 |
| LNd | 12 | 0 |
| LPN | 7 | 0 |
| DN1a | 4 | 0 |
| **sum** | **213** | **51** |

Two facts worth citing from it: the 213 are exactly **162 with `Class == 'circadian_neuron'` plus 51
with no `Class` at all** (all 51 are DN3 — 45 of them reached only by the mapping, 6 by nothing);
and **18 of the 213 carry no `Sub Class` whatsoever** — `s-LNv_b` 8, `l-LNv` 6, `s-LNv_a` 2,
`SLP463` 2 — so BANC names the lateral LNv group by `type` only, never by lineage. 43 distinct types
in all.

## A deck-corruption bug this round found and fixed

Re-running 08 failed with `this page is at index [2], not last`. That guard had been correct while
page 3 *was* the deck's last page; adding page 4 (`13`) made 08's page non-last, so 08 could no
longer re-run at all — and the suggested remedy ("re-run 05, then 07, then 08") would have rebuilt
the whole deck.

The first fix — drop my slide, append, move the new one back to its index — **corrupted the deck**.
python-pptx gave the appended slide a partname that the male-CNS page already owned, so page 3 and
page 4 both pointed at `/ppt/slides/slide4.xml` and the male-CNS page's content was destroyed. The
file still opened and still had 4 pages, so no other check noticed; only listing each page's
`part.partname` did.

The shipped fix is `own_slide()`: **edit the existing slide in place** — clear its shapes and drop
its image relationships — instead of removing and re-appending. `check_deck()` then asserts before
every save that no two pages share a part and every page has a title. Verified by running the page
build twice: 4 pages, 4 distinct parts, page 4 byte-identical to HEAD, pages 1–2 untouched, deck
size stable at 23.8 MB (the image-rel drop stops media accumulating across re-runs).

`13` uses the same two helpers rather than a copy — the page-ownership rule is one contract, not two.

## Timings

The manifest's `seconds` are null for this stamp: the render pass finished, then aborted at the
(then-still-wrong) ownership guard, which is before any manifest write; the `--skip-render` pass had
nothing to carry forward. From the render pass's stdout, and the reason 08 now writes the manifest
immediately after the render loop:

`A_native 187.1 s · B_mapped 185.6 · C_DN3 78.1 · D_curated 108.2 · A_or_C 199.9 · A_and_B 165.2 ·
A_and_C 56.1 · B_only 28.0 · A_only 16.0 · AC_not_B 19.0` — **1043.2 s ≈ 17.4 min** for 10 panels
over 1074 neuron-slots = **0.97 s/neuron**, matching sets3's 0.99.

## Provenance

`provenance.json`: **DROCAT `df2e14e` on `v4.5.0`, `drocat_dirty: false`** for both the render and
the compose — one head, unlike sets3 which straddled `e5a3856` → `df2e14e`. Page 3 is quotable on its
own pixels; the deck as a whole is not, because pages 1–2 still rest on the `full4` / `pop1` dirty
renders (AGENTS.md §8: grade the renders, not the compose).

## Superseded

sets3 (the 14-panel build) → `archive/2026-09-30_pre-sets4/records/`, with its render folder moved
beside sets1's and sets2's under `archive/2026-09-30_pre-sets4/data_raw/skeleton_profiles/`.
The membership export is unchanged at 213 rows — the panel set changed, the population did not.

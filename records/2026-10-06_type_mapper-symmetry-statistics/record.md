# 2026-10-06 — `39`: the symmetry statistics among the three datasets, per page basis

**Question.** Do the three datasets differ in how left/right symmetric their published clock
populations are — and which pairs differ? Within a page basis the 21 types are the SAME types in
all three datasets, so the design is repeated measures (21 blocks × 3 conditions); the values are
bounded in [0, 1] and skewed, so the non-parametric route: **Friedman** omnibus per basis,
**Wilcoxon signed-rank** post-hoc on the paired differences, **Holm** correction, **Kendall's W**
effect size, **Shapiro-Wilk** reported as the ANOVA refusal (all p < 2e-3 — the refusal earned
itself).

**Script.** `python analysis/39_symmetry_statistics.py`. Output:
`data/symmetry_per-type/symmetry_statistics.csv` (one row per test: Shapiro justification rows,
3 Friedman omnibus rows, 9 Wilcoxon post-hoc rows with raw + Holm-within + Holm-global p).

## What the numbers say

| basis | Friedman | Kendall's W | MCNS vs FAFB | MCNS vs BANC | FAFB vs BANC |
| --- | --- | --- | --- | --- | --- |
| page 1 (claims) | p = 7.4e-05 | (manifest) | p = 0.078 ns | **p = 0.0065 \*\*** | **p = 0.0315 \*** |
| page 2 (roster) | p = 6.2e-04 | | p = 0.225 ns | **p = 0.0151 \*** | p = 0.0655 ns |
| page 3 (validated) | p = 0.0191 | | p = 0.917 ns | p = 0.0831 ns | p = 0.0862 ns |

(Holm within each basis's 3 comparisons; the manifest also carries a global Holm over all 9.)

The reading: **BANC's symmetry profile differs from the male-side datasets on the claims and
roster bases**, and the differences **soften on the validated basis** — today's curation (16
removals, the retypes, the SMP540 addition) moved BANC's per-type profile toward the others'
without any claim changing. Zero-difference pairs were dropped per scipy's `wilcox` (usable n per
comparison in the CSV: 5–21).

**Consumed by `38`**: the swarm figure's brackets mark the within-basis Holm p values (stars +
exact p), and the slide's note states the three Friedman omnibus p values and the test family.

**Not claimed.** A descriptive statistic of the published populations — nothing here is about
biological symmetry claims, and no claim set moves.

## Sensitivity: Kruskal-Wallis + Dunn (the user asked; the data answered)

KW treats the three datasets as independent samples and ignores the type matching — the wrong
instrument for a repeated-measures design, and running it shows exactly what that costs:

| basis | Friedman (primary) | Kruskal-Wallis | Dunn post-hoc (Holm) |
| --- | --- | --- | --- |
| page 1 | **p = 7.4e-05** | p = 5.1e-04 | all pairs p = 1.0 |
| page 2 | **p = 6.2e-04** | p = 0.0121 | all pairs p = 1.0 |
| page 3 | **p = 0.0191** | p = 0.542 (ns) | all pairs p = 1.0 |

The matched design removes the between-type variance, which is where the signal lives; KW discards
that blocking and with it the effect (page 3 falls below significance; Dunn's Holm-adjusted pairs
never separate anything). Verdict: **not suitable here as the primary test** — Friedman + Wilcoxon
stands, and the KW/Dunn rows stay in the CSV as the recorded sensitivity. (They live in `39`'s
output marked `sensitivity`, are excluded from the `38` marking family, and the note column says
why.)

# 2026-11-10 — `244`: R-side `5thsLNv_LNd6` separated on ALL partners (LLR)

**Question.** Separate the two R neurons (12254, 11901) by connectivity, gracefully,
using ALL partners rather than the UI's top-25 truncation (user, 2026-11-10).

**Method.** Full partner-type profiles from the male-cns cache (no top-k). Each R
neuron scored by LLR = sum_t share_r(t)*log2((p_t+eps)/(q_t+eps)) against the two
L-anchor templates (13531=5th-LNv, 14633=LNd); generic partners contribute ~0, so
no arbitrary strip is needed. + = 5th-LNv, - = LNd. Non-circular (L templates only).

**Primary (>=3).**

| direction | R | LLR bits | assigned |
|---|---|---:|---|
| out | 12254 | +0.0443 | 5th-LNv |
| out | 11901 | -0.3647 | LNd_CRY+_ITP+ |
| in | 12254 | +0.1426 | 5th-LNv |
| in | 11901 | -0.0196 | LNd_CRY+_ITP+ |

Combined: 11901 -0.384; 12254 +0.187.

Both directions assign 12254->5th-LNv and 11901->LNd at >=3, a bijection equal to
the curation. This resolves the input-side 11901 near-tie that plain cosine left
(margin ~0); the LLR uses the long tail of weak differential partners.

**Robustness.** The headline is the COMBINED in+out LLR (per-direction bit scores
add as log-evidence; each direction is scored on its own partner set, so this is
not pooling partner vectors). The combined sign equals the curation at every
threshold 1-10 (llr_combined.csv), even where a single direction flips
(12254-out at 4; 11901-in at 1, 10). Per-direction, 12254-inputs and 11901-outputs
are sign-invariant; the complementary cells hold at >=3. Leave-one-type-out
jackknife at >=3 keeps the sign 100% (in-12254, out-11901), 98.4% (out-12254) and
92.2% (in-11901); eps=1e-2 flips in-11901. Details in llr_robustness.csv,
llr_scores.csv, llr_combined.csv.

**Significance (>=3).** One neuron per (side x type) cell means no across-neuron
test exists; the posed question is whether counting noise could flip the
assignment. Multinomial synapse bootstrap (B=2000, seed=20261110; anchors
resampled once per replicate, coupled):
12254 +0.187 [+0.081, +0.289] P(wrong sign)=0.0005; 11901 -0.384 [-0.501, -0.272] P(wrong sign)=0.0000; difference_12254_minus_11901 +0.571 [+0.430, +0.716] P(wrong sign)=0.0000.
Permutation cross-check (anchor log-ratio permuted across partner types, B=20000,
two-sided): 12254/combined p=0.7722; 11901/combined p=0.5361.
Full tables: llr_bootstrap.csv, llr_permutation.csv. Caveats: synapses within a
connection are clumped (multinomial is anti-conservative); partner-type support is
held fixed (bootstrap cannot invent unobserved partners).

**Decisions.** Read-only; no curation/deck/table edited. The settlement stands;
this is the graceful full-partner connectivity confirmation the user asked for.

**Files.** analysis/244_...; data/profiling_and_comparison/figures/
5thslnv_lnd6_full_partner_llr/ (scores, combined, bootstrap, permutation,
contributions, robustness, baseline cosine, error-bar figure, README);
this record + provenance + manifest.

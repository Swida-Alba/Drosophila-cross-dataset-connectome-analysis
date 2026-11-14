# 222 — dataset-level two-layer non-clock shell  (2026-11-04)

**Question.** What is the two-layer L1→L2 transmitter-motif composition of a typical non-clock type in FAFB, MCNS and BANC at `connection_ratio_adj > 1 %`, and where does the clock sit against that baseline? This is the non-clock control for `183`/`187`/`196`.

**Decisions (user, 2026-11-04).** E = ACh; I = GABA + Glut + histamine; O = DA/Ser/Oct/Tyr; U separate. Equal weight per target type; ≥5 neurons primary and all-types beside it; graph-wide clock exclusion with the published 1 % gate and `post_in` denominator; type-level L2 rows with a clock parity check and a sampled realisation audit. The His=O crosswalk is kept because `187`/`196` put histamine in O.

**Headline (equal-type mean, ≥5-neuron targets, five-segment EIO denominator).**

| dataset | direct (I→E+I→I) | all-three | all-three + modulatory | n types |
| --- | ---: | ---: | ---: | ---: |
| FAFB | 39.9% | 62.0% | 69.9% | 2233 |
| MCNS | 43.4% | 67.0% | 68.3% | 3600 |
| BANC | 38.8% | 61.5% | 74.7% | 3648 |
| F/M paired | 38.9% | 61.3% | 66.3% | 1,501 |

The all-three column is I→E + I→I + E→I; all-three + modulatory adds O. See `tables/01` for the five separate segments. The clock overlay is in `tables/07`; the clock is a central-brain population, so the central-only baseline (`tables/01`, scope `central`) is the fair comparison.

**Method.** Cached type-edge graph at the same ≥3-synapse floor and >1 % adjusted-ratio gate as `183`/`196`; L1 = W→T, L2 = V→W; the L2 row carries the full V→W type-edge weight, repeated once per target that uses W. Signs are edge-level NT majorities over participating presynaptic bodies. The 32 clock types and the 242/245/197 roster are removed from targets, L1 and L2. Canonical keys are the `183` AUTO-mapper keys; the ≥5-neuron filter uses the key's body count. Categories are the `187` visual/central/sensory/other/unclassified metadata; BANC is unclassified.

**Validation.** 53 checks passed, 0 failed.

**Caveats.** Anatomy, not physiology; the type vocabulary is annotation-specific with a median of 2–3 neurons per native type; the pooled view is optic-lobe heavy; type-level routes are not bodyId-resolved for every target; BANC predicted NT is unreliable and stays out of the FAFB+MCNS headline; the published denominator contains clock/untyped mass; His=I is this baseline's choice and His=O is the crosswalk.

**Provenance.** DROCAT `4be59fc52e213e0ee053bffda71b791ee56b67ea`, dirty=False; script `analysis/222_dataset_2hop_shell.py`; deliverable `data/clock-upstream-2hop/dataset_baseline/`.

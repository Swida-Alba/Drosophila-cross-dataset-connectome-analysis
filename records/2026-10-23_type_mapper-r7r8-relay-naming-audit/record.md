# 90 — native-vs-mapped relay naming audit for the R7/R8→clock merge  (2026-10-23)

**Question.** `89` now maps every non-clock node with DROCAT's cross-dataset resolver. How different is the native-string basis from the mapped basis, and which raw conserved paths are name collisions rather than homologs?

**Mapping used by the path run.** `89` keeps the custom clock-only `LabelMapper_clock_FAFB-MCNS-BANC.json` labels for the 21 clock targets (BANC: 44 native clock types → 21 settled), canonicalizes every other node through `canonical_merge_key`, and folds R7/R8-family relays into R7/R8. The `label_mapper_sha=99914b932bd3` in the lane manifest is the empty-map hash bug, not a sign that the clock mapping failed.

**Audit mapper.** `comparison.type_resolver.canonical_merge_key` against the male-CNS v1.0 namespace, loaded from `male-cns_v1_0/male-cns_v1_0_allneurons_neuron_df.csv` (version `1786874221366468492:46054064`). The audit re-derives the mapped path set from the `native_path` column and verifies it equals `89`'s `path` column. This is a read-only comparison; it does not rewrite `89`.

**Relay vocabulary.** FAFB: 219 relay types, evidence_only 8, mapped 202, unmapped 9; MCNS: 216 relay types, native 216; BANC: 49 relay types, conflict 5, mapped 32, unmapped 12. Only 24 relay types are spelled identically in all three volumes (union 345).

**Path coverage.** FAFB: 3,046/3,433 native-path rows (strongest realization per mapped path) with every non-source relay mapped/native; MCNS: 3,108/3,108 native-path rows (strongest realization per mapped path) with every non-source relay mapped/native; BANC: 193/307 native-path rows (strongest realization per mapped path) with every non-source relay mapped/native. `89`'s mapped paths: FAFB 3,433 / MCNS 3,108 / BANC 307.

**Conservation under the three bases.**

| basis | conserved | shared-2 | FAFB+MCNS | FAFB+BANC | MCNS+BANC | ≥2-volume | conserved share |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `raw_exact_strings` | 20 | 401 | 323 | 68 | 10 | 421 | 4.75% |
| `mapped_all_statuses` | 13 | 1582 | 1572 | 4 | 6 | 1595 | 0.82% |
| `mapped_confident_only` | 11 | 1501 | 1492 | 4 | 5 | 1512 | 0.73% |

**Raw conserved paths are not homolog-clean.** Only **1/20** exact-string conserved paths map to the same canonical path in all three volumes; the remaining 19 contain at least one renamed relay. Example: `R7->aMe12->5th-LNv` maps to FAFB `R7->aMe12->5th-LNv` but BANC `R7->aMe9->5th-LNv`. The native-string conserved set (20) must not be quoted as a homolog-conserved set.

**Why the mapped conserved share stays low.** Mapping aligns FAFB and male-CNS strongly (shared FAFB+MCNS paths rise from 323 to 1,572), but BANC contributes only 49 relay types, 12 are unmapped and 5 conflict, and only 193/307 BANC native paths have all relays confidently mapped. The three-way exact sequence is limited by BANC's relay repertoire and path coverage, not by clock target naming.

**Decision.** `89` is now the mapped basis; the `91` network uses the FAFB+MCNS shared mapped paths. Keep status provenance in the tables and quote the confident-only count alongside the all-status sensitivity; the native-string count is retained only as the audit baseline.

**Provenance.** DROCAT `495a6ac52c4bc7e946ad0b26cedd2bfa273b79a2`, branch `HEAD`, dirty `False`.

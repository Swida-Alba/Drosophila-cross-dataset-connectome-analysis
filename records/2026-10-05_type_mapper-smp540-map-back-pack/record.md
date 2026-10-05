# 2026-10-05 — `34`: the SMP540 map-back pack

**Question.** Can `33`'s scattered evidence and the witness run's DN1pD branch scene be assembled —
nothing recomputed — into one folder a reader can open without this repo, the way `25` packed the
CB4091/SMP217 allocation?

**Script.** `python analysis/34_pack_smp540_map_back.py`. Resolves the newest
`type_mapper-smp540-map-back-<stamp>/` with a `summary.json` (`20261005_194943`, adopt `ready`),
refuses if that run recorded problems, and copies.

**Output.** `data/processed/SMP540_map_back_FAFB/` — 25 files:

- `SMP540_to_FAFB_DN1pD_mapping.csv` — 1 row × 40 columns: identity, the curation's
  who/when/method/evidence/note, the per-cell TM VEV readings (pool_category empty everywhere,
  backward top-1 unanimous, window call census, best rank_union), the curated cell's primary
  source/morphology, the connectivity rank/cosine/LOO, BANC's index columns including the
  non-clock NBLAST counter-reading, `adopt`/`adopt_reason`, the joined counter-evidence, and the
  sha256 of the run every number came from.
- `mapping_evidence/` — `33`'s nine tables verbatim (sha256 per file in the manifest).
- `scene_DN1pD_branch/plot-3d_FAFB_branches_DN1pD_20261003_012203/` — 13 files / 20.5 MB copied
  out of the curated run's `visualization/` (original left in place; per-file sha256 in the
  manifest). `branches_DN1pD_neuron_info.csv` row `viz_layer=4` is the probe; `viz_layer=0` is
  `720575940612153842` (`DN1pD`), the backward top-1 source itself — the map-back picture.
- `README.md` — the claim and what it is not (verified_added, not a claim; BANC stays 198/182),
  the instrument table, the four bounded readings (window never strong; the SMP540 homonym as a
  live counter-reading; the examinee rival branches; the n=5 LOO), the file glossary, and the
  provenance chain curation → `32` → `33` → pack → `35`.
- `pack_manifest.json` — hashes for every file, sources, scene block, gates passed, limits.

Untracked per §3, exactly like the CB4091/SMP217 pack it mirrors; cited from ARTIFACT_INDEX.

**Next.** `35` publishes the validated table on the 197 base with this neuron as `verified_added`,
settled `DN1pD`.

## Rename + re-pack (2026-10-05 ~20:09, same evening)

The pack folder was renamed on the user's instruction to carry the volume prefix:
`data/processed/SMP540_map_back_FAFB/` → **`data/processed/BANC_candidate_SMP540_map_back_FAFB/`**
(the MCNS pack was renamed the same way, to `MCNS_candidate_CB4091_SMP217_map_back_FAFB/`). `34`
was then re-run at the new path: the mapping CSV re-gathered **byte-identical** from the same
evidence run (`20261005_194943`), the README and gates unchanged, and the manifest regenerated so
its one self-reference (`scene.copied_to`) names the new path. The pre-rename pack (identical
content, stale self-reference) is archived at
`archive/2026-10-05_superseded/200915/data/processed/BANC_candidate_SMP540_map_back_FAFB/`.
`35 --dry-run` re-verified green against the re-packed folder: the published
`BANC_validated_198.csv` is unaffected (its input CSV hash did not move).

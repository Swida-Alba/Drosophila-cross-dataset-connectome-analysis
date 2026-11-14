# Secretory module membership vs zero counts in the module I/O proportions (2026-11-04)

**Question.** `208`'s `module_io_all_excitatory_proportions.csv` shows
`MCNS_paths = 0` on **every** secretory input row and on CRZ / DH31 / ITP
output. Were the right source/target neurons found, or does the naming differ
across datasets?

**Method.** No new pathfinding. Four reads of the same question:
`102`'s census kept rows (who is in each substance group per volume); every
neuropeptide-named native type in each volume's own neuron index, enrolled or
not; DROCAT's **type mapper** (`comparison.type_resolver.canonical_merge_key`,
male-CNS v1.0 namespace) for each of those names; and the `103` group-level
discovery provenance, which records per module→clock pair whether a path was
found at all (`scope_no_path_pairs`).

## Answer

**The source neurons are found correctly; the MCNS input zeros are real
`no_path` results, and only CRZ / DH31 are a naming problem.**

1. **MCNS input = no path, not missing members.** male-CNS enrolls its
   endocrine neurons — CAPA 8, DH44 6, DILP 16, DMS 6, Hugin 4, ITP 7,
   NSC_unknown 24 — and the typed lane asked all **7 × 32 = 224**
   module→clock pairs and returned **224 `no_path`** (0 pairs with a path).
   The same groups do have clock→module paths (CAPA 88,462, NSC_unknown
   82,258, DILP 26,564, Hugin 23,000, DH44 22,713, DMS 18,747 accepted type
   paths), so in male-CNS the endocrine cells sit **downstream** of the clock,
   not upstream of it. FAFB also finds no input path for CAPA, Hugin and ITP
   (32 pairs each); BANC finds none for the same seven groups except CRZ and
   DH31.
2. **CRZ is the one genuine naming split.** male-CNS calls its CRZ cells
   `CRZ01`/`CRZ02` (2 + 2 neurons) and FAFB has `CRZ01` (4). The mapper does
   recognise them across volumes (`CRZ01` ↔ `CRZ01`, status `evidence_only` /
   `native`; BANC's `CRZ01,CRZ02` maps to `CRZ02`), but `102` seeds secretory
   by **endocrine annotation** (`super_class == endocrine`, `cb_endocrine` /
   `vnc_endocrine`), and these cells carry no such annotation, so they were
   seeded into `other_peptidergic` instead — `secretory_CRZ` therefore has
   **0 male-CNS members**, and FAFB's `secretory_CRZ` (6) is the separate
   `l_NSC_CRZ` neurosecretory set. BANC's seed is a name pattern, so its
   `secretory_CRZ` (10) mixes both. The three volumes' `secretory_CRZ` are not
   the same neuron set, which is why no CRZ input row can ever be FAFB+MCNS
   shared.
3. **DH31 is absent, not misspelled.** The male-CNS index has no DH31-named
   neuron at all, so `secretory_DH31` is legitimately FAFB 6 + BANC 6.
4. **ITP output is a no-path result in both shared volumes.** `secretory_ITP`
   returns 32 `no_path` pairs in FAFB and in male-CNS; only BANC has clock→ITP
   paths (30 pairs, 6,641 accepted type paths), so the row is `BANC only`.
5. **The VNC `dMS*` cells are excluded by rule.** `dMS2/dMS5/dMS9/dMS10`
   (26 male-CNS, 20 BANC neurons) match the DMS name but are not
   neurosecretory; `102`'s comment records that exclusion, so `secretory_DMS`
   is the endocrine `DMS`/`m_NSC_DMS` set only. A name-only grouping would
   have silently changed the group.
6. **Name matching alone is unsafe.** FAFB's clock type `LNd_CRY+_ITP+`
   matches the ITP pattern and canonicalises to `5thsLNv_LNd6` — a clock
   neuron, correctly kept out of `secretory_ITP`.

## Zero-reason census of the 18 secretory rows

| direction | module | FAFB | MCNS | BANC | row reason |
| --- | --- | --- | --- | --- | --- |
| input | CAPA | no_path | no_path | no_path | no_path_in_FAFB+MCNS |
| input | CRZ | has_paths | **no_members** | has_paths | no_members_in_MCNS |
| input | DH31 | has_paths | **no_members** | has_paths | no_members_in_MCNS |
| input | DH44 | has_paths | no_path | no_path | no_path_in_MCNS, FAFB has cone paths |
| input | DILP | has_paths | no_path | no_path | no_path_in_MCNS, FAFB has cone paths |
| input | DMS | has_paths | no_path | no_path | no_path_in_MCNS, FAFB has cone paths |
| input | Hugin | no_path | no_path | no_path | no_path_in_FAFB+MCNS |
| input | ITP | no_path | no_path | no_path | no_path_in_FAFB+MCNS |
| input | NSC_unknown | has_paths | no_path | no_path | no_path_in_MCNS, FAFB has cone paths |
| output | CAPA | has_paths | has_paths | has_paths | FM shared, not all-excitatory (0/423) |
| output | CRZ | has_paths | **no_members** | has_paths | no_members_in_MCNS |
| output | DH31 | has_paths | **no_members** | has_paths | no_members_in_MCNS |
| output | DH44 | has_paths | has_paths | has_paths | no exact shared type path |
| output | DILP | has_paths | has_paths | has_paths | FM shared, not all-excitatory (0/239) |
| output | DMS | has_paths | has_paths | has_paths | no exact shared type path |
| output | Hugin | has_paths | has_paths | has_paths | 17 all-excitatory of 610 (2.79 %) |
| output | ITP | no_path | no_path | has_paths | no_path_in_FAFB+MCNS |
| output | NSC_unknown | has_paths | has_paths | has_paths | no exact shared type path |

## Decision

No group is rebuilt here. The CRZ split is the one item worth a decision:
folding `CRZ01`/`CRZ02` into `secretory_CRZ` in all three volumes would make
the substance group the same neuron set everywhere, but it moves 4 FAFB and
4 MCNS neurons out of `other_peptidergic`, so it changes published module
membership and needs the user's call. The other zeros are measurements, not
defects, and are now labelled per volume in the audit table.

## Files

- `analysis/227_secretory_membership_audit.py` (this run; first filed as `215`
  and renumbered after a parallel session claimed `214`/`215` for the
  driver-line scripts).
- `data/clock-paths-32types/module-summary/secretory-audit/` — `README.md`
  and `tables/secretory_membership_per_dataset.csv` (51 native types),
  `secretory_unenrolled_names.csv` (12), `secretory_path_evidence.csv` (50),
  `secretory_zero_reasons.csv` (18 rows with per-volume reasons).
- Read beside `208`'s own record and `data/clock-paths-32types/modules/
  census/` (the membership source).

**Provenance.** DROCAT `4be59fc5`, clean; the mapper snapshot is
`male-cns_v1_0_allneurons_neuron_df.csv` version
`1786874221366468492:46054064`.

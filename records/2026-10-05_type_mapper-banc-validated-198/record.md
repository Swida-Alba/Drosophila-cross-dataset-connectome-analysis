# 2026-10-05 — `27`: 198 validated BANC neurons, because a rejection a person corrected is not a loss

**Question.** With the disposition token moved to `16`'s new `match_annotation` column, which rows is
this table actually entitled to remove? The curator's `x` on three neurons says the *mapper's type*
failed; their `human_verified_type` on the same three says the *neuron* belongs here. Removing them
would publish the rejection while ignoring the correction sitting one column away.

**Decision (the curator's, asked directly).** Keep them, retyped. So the removal set is **the 15
rejections nobody corrected**, and the deliverable is renamed:
`data/clock_validated_expanded/BANC_validated_198.csv` (198 × 11, `48b9cd949100…`), with
`BANC_validated_196.csv` moved to `archive/2026-10-05_superseded-validated-196/data/clock_validated_expanded/`
by `git mv` — one rename in history, nothing deleted (§3). The script followed the output:
`analysis/27_banc_validated_196.py` → **`analysis/27_banc_validated_198.py`** (`git mv`), so no reader
is sent to a script whose name contradicts the file it writes.

**Script.** `python analysis/27_banc_validated_198.py`, on `16`'s split roster
(`records/2026-10-05_native-and-mapper-clock-tables/`) and the curated file with its new
`human_verified_type` column. DROCAT `6020293`, `drocat_dirty: true` in this run's
`provenance.json` — a sibling session has DROCAT's type-mapping UI files open; no DROCAT module runs
here (three `read_csv` of committed tables), so the input digests in the manifest are the contract.

## The census

| | 10-04 basis | this run |
| --- | --- | --- |
| removals | 17 (`f` 9 / `s` 4 / `x` 4) | **15** (`f` 10 / `s` 3 / `x` 2) |
| coded in the curated file | 17 | **18**, of which **3** carry a corrected type |
| rows / claims | 196 / 181 | **198 / 183** |
| empty-coded kept | 60 | 59 |
| removed from the FAFB side | s-CPDN3D 6, s-CPDN3A 5, s-CPDN3C 3, s-CPDN3E 2, LPN 1 | s-CPDN3D 6, s-CPDN3A 5, **s-CPDN3C 1**, s-CPDN3E 2, LPN 1 |
| settled_type | 196/196 | **198/198**, basis `mapper_unique` 189 + `curated` 6 + **`human_retyped` 3** |

`s-CPDN3C` losing 1 instead of 3 is the whole difference: `CB1709` and `CB2568` stay, plated as
`DN1pD`. In this table the `DN2` row now holds 3 neurons and `DN1pD` 7.

## Gates this run added, and what each one refuses

- *a token must reach this table with a type*: `match_annotation != '' and custom_annotation == ''` in
  the output → refuses. The 15 removals are exactly the complement, checked against the curated file's
  own split, so neither side can move alone.
- *a retype must arrive with its neuron*: the table's corrected rows must be the curated file's
  `retyped` set bodyId-for-bodyId.
- *`human_verified_type` without a code* refuses at the read — that is
  `banc_mapped_type_annotations.csv`'s job, not a revalidation's.
- the 10-04 trio still fires: token ↔ code, `16`'s token count (18) ↔ the curated census, and no
  `16` edit (`out[EXPECTED_COLUMNS].equals(...)`, now ten columns, with the row order pinned to `16`'s).
- `16`'s roster re-verified unchanged after the write: `1660648d2cd4…`.

**Witness, unchanged in kind:** every removal is an `unmatched` pool target in the curated cell's own
`expansion/target_matches.csv` with the branch the annotation names, and has no non-`unmatched` row
there; `27` refuses a removal that the same cell verifies elsewhere.

## Next

`28`/`21` place BANC by `settled_type`, so pages 2-4 of
`figures/type_mapper-clock_profile_plate.pptx` are stale until a render pass on the 198 basis
(both dry-run green now: `DN1pA` 9 → 8, `DN2` 2 → 3, `DN1pD` 5 → 7, `s-CPDN3C` 20 → 19). The plate
deck is open in PowerPoint and DROCAT's tree is dirty, so those pixels would be working figures
regardless — a quotable re-render wants DROCAT committed first (§5, §8).

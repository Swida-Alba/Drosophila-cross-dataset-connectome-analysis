# 2026-10-05 (evening) — `27` re-pinned: 197 validated BANC neurons on the curator's final pass

**Question.** The curator's final pass coded **22** of the 77 `unmatched` targets (10 `f` + 12 `x`;
the letter `s` retired) and split the `x` into 6 `retyped_clock` and 6 `unmatched_excluded` — 4 of
them answered by a `(non-clock)` name. The morning cut's table (`BANC_validated_198.csv`, 18 coded /
3 corrected) was frozen behind its pinned `EXPECTED` while that pass sat in the roster. With the
user's authorisation given this evening, what does the same rule publish now?

**Decision (the user's, asked directly).** Authorise the re-pin: same removal rule, no rule change —
`EXPECTED` moves to the measured census and the deliverable is renamed
`data/clock_validated_expanded/BANC_validated_197.csv` (197 × 11, `cf36f12f3e8a…`). The frozen 198
moved to `archive/2026-10-05_superseded-validated-198/data/clock_validated_expanded/` by `git mv`
(one rename in history, nothing deleted, §3), and the script followed the output:
`analysis/27_banc_validated_198.py` → **`analysis/27_banc_validated_197.py`** (`git mv`).

**Script.** `python analysis/27_banc_validated_197.py`, on `16`'s split roster
(`BANC_native_and_mapper.csv`, regenerated 18:12 with the final pass — 22 disposition rows, 12 typed)
and the curated file `user_data/tmvev_banc_unmatched_annotations.csv` (10 `f` / 12 `x` / 55 empty).
DROCAT `007b862c`, `drocat_dirty: true` — no DROCAT module runs here (three `read_csv` of committed
tables), so the manifest's input digests are the contract.

## The census

| | the frozen 198 (morning cut) | this run |
| --- | --- | --- |
| removals | 15 (`f` 10 / `s` 3 / `x` 2) | **16** (`f` 10 / `s` 0 / `x` 6) |
| coded in the curated file | 18, of which 3 corrected | **22**, of which **6** corrected |
| rows / claims | 198 / 183 | **197 / 182** |
| empty-coded kept | 59 | 55 |
| removed from the FAFB side | s-CPDN3D 6, s-CPDN3A 5, s-CPDN3C 1, s-CPDN3E 2, LPN 1 | s-CPDN3A 5, s-CPDN3D 5, s-CPDN3E 2, **DN1pC 1, DN1pE 1**, LPN 1, s-CPDN3C 1 |
| retyped, settled on the human type | 3 (`DN2`, `DN1pD` ×2) | **6** (`DN2`, `DN1pD` ×2, `DN1pC`, `s-CPDN3A`, `s-CPDN3D`) |
| settled basis | 189 sole / 6 curated / 3 human_retyped | **185 sole / 6 curated / 6 human_retyped** |

No BANC type empties: `s-CPDN3B` still loses nothing, and `DN1pE` / `LPN` each lose 1 while keeping 4
/ 6 rows. The 6 retyped rows are also the 6 that settle away from their cell's first token.

**Vocabulary artifact fixed with the re-pin**: the frozen 198's three retained-retyped rows carried
`unmatched_excluded` in `match_annotation` (written before `retyped_clock` existed in `16`'s token
map) even though their settled basis was `human_retyped`; this run's file carries `retyped_clock` on
all six, so token and basis finally agree on the face of the table.

**Gates.** All carried over unchanged — token-per-code cross-check against `16`, the survival gate (a
token may reach this table only as `retyped_clock`), the `target_matches.csv` witness for every coded
neuron, positional verbatim survival of `16`'s rows, settled gates, basis census closing to 197.

## Next

- Deck pages 3–4 and `28`'s BANC basis are stale on this file (the earlier pending render on the 198
  basis never ran; the basis has since moved again). A quotable re-render wants DROCAT committed
  first (`drocat_dirty: true`, and the plate deck is open in PowerPoint).
- The SMP540 verified-addition workflow (`analysis/32`–`35`, this session) builds its table on THIS
  file as the base, one `verified_added` row on top.

## Output moved to the workspace (2026-10-05 ~20:29, user instruction: align BANC with MCNS)

The male-CNS published folder holds ONE validated file (`26`'s 245) — no intermediate ever sits
beside it. BANC's folder briefly held two (this 197 plus `35`'s 198), so on the user's instruction
this table is a **workspace intermediate** like `23`'s route population: the re-run above
published it at `data/type_mapping/FAFB-to-BANC/BANC_clock_revalidated_197.csv` (same inputs,
same census, same sha256 `cf36f12f3e8a…` — the manifest above is the re-run's), and the copy that
sat in `data/clock_validated_expanded/` is archived at
`archive/2026-10-05_superseded-validated-197/`. `35` no longer reads any validated file: it
recomposes the base from `16`'s roster minus the removal set certified in THIS run's manifest
(input-sha gated) and proves the recomposition by reproducing the archived 197 cell for cell.

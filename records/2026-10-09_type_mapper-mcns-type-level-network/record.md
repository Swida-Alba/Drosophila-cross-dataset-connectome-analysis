# 2026-10-09 — `48` re-rendered on a clean DROCAT: the type-level view becomes quotable

**Question.** Not a new figure. DROCAT went clean mid-evening (`acaf300`, then `db33395` with nothing
dirty), while `48`'s view had been rendered on a dirty `86032f3` — a working figure under §5. The
user chose to re-render **`48` only**, leaving `46`'s four-column view and deck pages 9-10 on their
own dirty grades rather than re-drawing five deliverables to make one sentence uniform.

**Script.**

```
python analysis/48_mcns_type_level_network.py --stamp 20261009_001000
python analysis/44_export_network_backups.py          # the whole family set, seven views
```

**Versions.** `male-cns:v1.0` and `flywire_FAFB_v783`; DROCAT `db33395`, **`drocat_dirty: false`** →
**quotable**. The clock crossed midnight between the two passes, so the record topic keyed to
2026-10-09 and this is its own folder rather than an overwrite of
`records/2026-10-08_type_mapper-mcns-type-level-network/` — the date-keyed-manifest trap from earlier
today, arriving in the harmless direction.

## What moved, and what did not

* The **edge list did not change**: `MCNS_type_level_validated_edgelist.csv` reported
  `unchanged — the derivation is deterministic`, still `sha256 383d5e390331…`. A clean re-render of a
  figure whose data is a function of the table changes the pixels' provenance, not their content.
* The view is `MCNS_validated_type_level_network-20261009_001000.html` — 1,982,837 B,
  `sha256 b04a0b2aedee…`, offline, and every gate reproduced: 10 nodes at the authored positions
  ≤0.5 px, two fills, zoom 1.40 with the rendered box on 395..920 × 61..761 inside 1320×822, and the
  painted widths still 5.0 / 2.143 / 1.071 / 0.714 px for 14 / 6 / 3 / 2 neurons — ink ratio 7.00
  against count ratio 7.00.
* The committed `20261008_235900` generation retired **with its layout backup**, both into
  `archive/2026-10-09_superseded/000557/data/clock_validated_expanded/` — the retention rule written
  a few hours earlier doing its job on its first real test. Both archived files were re-hashed
  against `HEAD:` and match byte for byte, so the citation in yesterday's record still reaches the
  same bytes.
* `44` re-exported all **seven** backups on the clean head. `48`'s is again the one that has to
  preserve ink rather than only arrangement: the restore gate put all seven authored edge widths
  back within 0.05 px. The other six changed digest for the measured reason only — `timestamp` and
  `state.timestamp`.

## Why the other figures were left alone

`46`'s four-column view and the deck's `SMP227` pages are also dirty-tree renders, but lifting them
means re-drawing pixels that are already correct: `46` would archive a generation the user has seen,
and the deck's pages 9-10 cannot be lifted by a recompose at all — `45 --skip-render` would re-grade
the COMPOSE while the pixels stayed on `36ad234`, which is §7's *one grade word on a two-grade
figure* in reverse. A full lift needs the scenes re-rendered and the two pages dropped and
re-appended. That is a separate decision, not a cleanup.

## Files

* `data/clock_validated_expanded/MCNS_validated_type_level_network-20261009_001000.html` (quotable)
  with its `-layout-bak.json` (9,281 B, `34fb4034a76f…`).
* `MCNS_type_level_validated_edgelist.csv` — unchanged bytes, unchanged digest.
* Superseded generation + backup: `archive/2026-10-09_superseded/000557/data/clock_validated_expanded/`.
* `records/2026-10-09_type_mapper-network-view-backups/backup_manifest.json` — the seven-view set.

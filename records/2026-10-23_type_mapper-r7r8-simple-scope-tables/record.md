# 95 — type-simple per-pair scope tables  (2026-10-23)

**Question.** Build the common max-of-local Lt reference and each volume's local production bound for the type-simple scoped runs.

**Inputs.** The three `scoped_simple_v1/discover/<ds>/scope_table.csv` runs (`--type-revisit-policy simple`, discovery cap 7, hard cap 8).

**Result.** 42 pairs. Common reference: Lt {2: 3, 3: 11, 4: 16, 5: 10, 6: 2}; bounds {4: 3, 5: 11, 6: 16, 7: 10, 8: 2}; statuses {'exhausted': 42}; no_path []. Per-volume type maps {'FAFB': 'bf4908dff149', 'MCNS': 'd997b9e7056c', 'BANC': '2a8bfacc7765'}.

**Rule.** The common reference uses `Lt = max(Lt_FAFB, Lt_MCNS, Lt_BANC)`; `max_hops = min(Lt + 2, 8)`. The production tables use each volume's own `Lt_i` and `min(Lt_i + 2, 8)` so a deep pair in one volume cannot inflate another volume's enumeration. A non-exhausted discovery row is carried as `validation_cap`; a pair with no volume reaching a path has no bound.

**Caveat.** The revisit policy is `simple`: no type-revisit path is in this universe, unlike the earlier bounded-revisit scope tables.

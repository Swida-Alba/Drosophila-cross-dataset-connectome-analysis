# `custom_annotation` on the BANC roster now carries the curator's dispositions

**Date** 2026-10-04 · **Script** `analysis/16_native_and_mapper_tables.py --stamp dispositions1`
**Asked for:** "based on `user_data/tmvev_banc_unmatched_annotations.csv`, annotate the
`custom_annotation` column of `data/clock_native_and_mapper/BANC_native_and_mapper.csv` with
`unmatched_soma_location`, `unmatched_fragments`, `unmatched_excluded` for the 17 neurons invalidated
so removed in `data/clock_validated_expanded/BANC_validated_196.csv`."

Written by `16` from the curated file, not edited into the CSV: §3 makes `data/clock_native_and_mapper/`
a script output, so a hand edit would be overwritten by the next run and would not be reproducible.
`user_data/` stays read-only input.

**Result:** BANC's roster is still **213 × 9** and still reads **198 claims**; **exactly 17 cells
changed**, all in `custom_annotation`, and nothing else moved — `fafb_mapped_type`, `mapper_status`,
the tiers, male-CNS's table (`fc11f0450eb45bd5…` byte-identical) and `15`'s pair tables.

| token | rows | from curator code | meaning (their words) |
| --- | --- | --- | --- |
| `unmatched_fragments` | 9 | `f` | fragments only |
| `unmatched_soma_location` | 4 | `s` | wrong soma location |
| `unmatched_excluded` | 4 | `x` | wrong typing |

The 17 bodyIds the roster annotates are **exactly** the coded rows of the annotation file — compared as
sets, not counted (`27` gates the same equality from its side). All 17 are tiered `claimed`, which is
the point: the mapper adopted them and a person then rejected the mapping.

## The column now holds two kinds of value, and that had to be said out loud

`custom_annotation` used to mean one thing — *the FAFB clock type a person settled this neuron on* — and
three consumers relied on that:

- **`16.settled_type()`** returned the annotation as the settled type. A token is not a type, so it
  would have published `unmatched_fragments` as a neuron's FAFB letter. Now a token returns **blank**
  with a new basis, `curator_invalidated` — an invalidated mapping settles to nothing. Measured:
  `settled_type('unmatched_fragments', 's-CPDN3A') → ('', 'curator_invalidated')`, while
  `('s-CPDN3A', 's-CPDN3A') → ('s-CPDN3A', 'curated')` and `('', 'LPN') → ('LPN', 'mapper_unique')`.
- **`27`** removed rows because the curator's file said so; it now also requires that the roster's
  token matches each code, that no token survives into the 196, and that the two counts agree. So the
  two files cannot drift apart silently — and because the 17 are precisely the removed rows,
  `BANC_validated_196.csv` came out **byte-identical** (`88150edbdc1f46ab…`): the annotation changes
  only what this table does not contain.
- **`21`** plated BANC's 213 neurons with `row_type = custom_annotation or fafb_mapped_type`, so a token
  would have become a plate row name and `21` would refuse (`"is not one of §0's 21 types"`). Per the
  user's decision it now treats a token as *not a row name* and plates those neurons on
  `fafb_mapped_type`, recording `row_from = "fafb_mapped_type (custom_annotation is a curator
  disposition)"`. **Proved inert for the deck**: replaying the old rule over `16`'s previous roster and
  the new rule over the current one gives an identical `{FAFB type: [bodyIds]}` census, and that census
  matches `records/2026-10-03_type_mapper-banc-213-pages-banc213/banc213_rows.csv` exactly — 213 rows,
  21 types, `row_from` 207 mapped / 6 curated. Pages 5–6 need no re-render.
- **`28`** (another session's in-progress script) plates the validated 196, so it never sees a token and
  needs no change.

`16` also refuses a neuron that carries **both** kinds at once (a settled type from
`user_data/banc_mapped_type_annotations.csv` and a disposition): the two statements contradict each
other. Measured today: 0 overlap — the 6 `SMP217` assignments are `not_mapped`, the 17 dispositions are
`claimed`.

## Inputs and gates

New input: `user_data/tmvev_banc_unmatched_annotations.csv` (77 rows, BANC only — male-CNS has no
disposition source, so its roster is untouched by construction). The reader refuses an unknown curator
code, a file whose `pool_category` is not uniformly `unmatched`, and one neuron coded twice with two
different codes. Census additions: `custom_annotations_are_dispositions` **17**,
`dispositions_by_token` `{unmatched_excluded: 4, unmatched_fragments: 9, unmatched_soma_location: 4}`,
and `custom_annotations_written` **23** = 6 types + 17 tokens. `16`'s BANC table digest
`80dabfb42397ffd0…` → **`810238738984f7e5…`**; the tier gate still prints `claimed 198 / pooled 2 /
evidence_reached 7 / not_mapped 6` and `page3_ac_not_b_agreement: 15`, and `10`'s nine A−B neurons still
reproduce neuron for neuron.

Six refusals demonstrated in an isolated tree (`/tmp/probe_disp`, real inputs copied, every case
restored, baseline passing before the first mutation and after the last) — three in `16`, three in `27`:

| seeded defect | what it said |
| --- | --- |
| the four `x` rows recoded `q` | "unknown curator code 'q' -- 16 knows only ['f', 's', 'x']" |
| a `SMP217` neuron given both its type assignment and a disposition | "1 neurons carry BOTH a settled FAFB type and a curator disposition (['720575941485617037']) -- one invalidates the mapping the other resolves" |
| the same neuron with its type assignment removed, so a token sits on a `not_mapped` row | "disposition 'unmatched_excluded' on a neuron no FAFB clock flow reached -- there is no mapping here to invalidate" |
| `27`: one coded neuron carrying the neighbouring token | "1 coded neurons do not carry their own token in 16's custom_annotation: [('720575941434192910','f','unmatched_soma_location')]" |
| `27`: a token added to a neuron that survives | "1 disposition rows survived into the validated table (['720575941523231735']) -- the roster says the curator rejected them; 16 carries 18…" |
| `27`: one token cleared from the roster | "…do not carry their own token… ; 16 carries 16 disposition rows but the curator coded 17 -- one side moved without the other" |

## Grading

DROCAT `f35e96599c3f`, `drocat_dirty: true`, and neither script imports a DROCAT module: `16` reads `14`'s
and `15`'s committed CSVs, two neuron-index parquets and three `user_data/` files; `27` adds the
ingested cell's export. So the flag does not reach these numbers — the same argument `16`'s 10-02, 10-03
and the disposition-less 10-04 passes make. The dispositions themselves are the curator's 2026-10-03
codes on the `family`/`curated` cell whose fingerprint is `dc24a1d` **dirty**, recorded in
`records/2026-10-03_tmvev-banc-unmatched-annotation/`; this pass publishes their verdict, it does not
re-grade it.

## Next

1. `data/clock_mapped/` and the plate pages are untouched, so nothing downstream needs re-running; but a
   reader who wants the disposition *and* the type side by side should read `16`, not `27` — the
   validated table deliberately contains neither the 17 rows nor their tokens.
2. If male-CNS's route population is ever revalidated the same way, `16` needs only a
   `DISPOSITION_SOURCE["MCNS"]` entry; the gates and the `settled_type` branch already hold.

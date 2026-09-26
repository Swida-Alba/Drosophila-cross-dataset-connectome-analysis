# 2026-09-26 — bootstrap

**Question:** give the article's code and cited data a version-controlled home,
without putting a single commit on DROCAT's `v4.5.0`.

**Scripts run:** none. This record documents the setup, not an analysis.

## What this folder is

`_clock_production/` is a repository of its own, nested inside the DROCAT
checkout, with history unrelated to DROCAT — chosen over a real orphan branch
because an orphan branch deletes the folder from the working tree on every
`git switch v4.5.0`, and DROCAT's tree had uncommitted work throughout.

**Named `_data_production` when it was created, renamed the same day** to
`_clock_production`, with the branch following (`data-production` →
`clock-production`). A `git mv` of the folder carries `.git` with it, so all four
commits and the `archive/clock-connectome` branch are the same objects as before;
the pre-rename paths in the black measurement below are the same files under
their old directory name.

- DROCAT side: one line, `/_clock_production/`, in `.git/info/exclude` (a local
  file), plus `_clock_production` added to `tool.black`'s `extend-exclude` in
  `pyproject.toml` so a root-level `black .` cannot reformat these files.
  Measured, not assumed: `black --check .` from the DROCAT root named 438 files
  before the edit — including `_clock_production/drocat_backend.py` and a
  deliberately mis-formatted probe — and 436 after, with the two
  `_clock_production` paths the only difference and no new paths appearing.
  Black is not installed in either interpreter (`drocat-4.5.0` has none, and
  `black==22.0.0` as pinned in `pyproject.toml` does not exist on PyPI — the 22.x
  line starts at 22.1.0; 22.12.0 was used from a throwaway venv, since 22.3.0
  rejects the repo's `py311` target). **Committed as DROCAT `d7da979`**, which
  also moved the dev pin to 22.12.0 and updated the two commented restatements in
  `requirements*.txt`. Until then these hunks were swept once by a concurrent
  session's `git stash` (13:41:53) and restored by its pop — uncommitted work in
  a shared tree has no durability, which is why the exclusion is now in history
  rather than left in the working copy.
- Rules inherited from the `clock-connectome` skeleton (AGENTS.md §1–§6, kept in
  intent); its two commits are reachable here as branch `archive/clock-connectome`
  (`2590ada`, `5b4288a`). The skeleton folder itself was removed from the
  machine once the census below passed.
- The bridge is `drocat_backend.py`: it resolves DROCAT (or `$DROCAT_ROOT`),
  exposes `RAW/PROCESSED/USER_DATA/RECORDS/output_root()`, and records
  `provenance.json` per run — sha, branch, **dirty flag**, interpreter.

## Inherited data: `data/raw/type_mapping/FAFB-to-{BANC,MCNS}/type_mapper_results/`

Six files came out of `clock-connectome/user_data/type_mapping/`, all from one
DROCAT Inter-Dataset / type-mapping session. They now sit beside the 2026-09-26
re-run in the per-direction folders, so the two snapshots are comparable in
place (their hashes are unchanged; `record.md` in
`2026-09-26_type-mapping-clock-baseline/` holds the pair-level diff).

- **Produced by:** the DROCAT UI's type-mapping export, stamped
  `20260910_135121` (2026-09-10 13:51:21). The latest DROCAT commit before that
  timestamp is `5cf344e` (2026-09-10 03:51:28 +0800); the working tree itself was
  not recorded, so no commit can be claimed for these files.
- **Content, measured with `dtype=str` on 2026-09-26:** `circadian_clock` type
  mappings out of `flywire_FAFB_v783`, `matched_column = cell_type` throughout,
  one table per target.
  | Target | Rows | Source types | Target types | `mapping_status` | `relationship` |
  | --- | --- | --- | --- | --- | --- |
  | `banc_v888` | 44 | 21 | 42 | 12 `mapped`, 32 `valid_split_evidence` | 28 1-to-N, 12 1-to-1, 4 N-to-N |
  | `male-cns:v1.0` | 43 | 21 | 40 | 11 `mapped`, 32 `evidence_only` | 29 1-to-N, 9 1-to-1, 3 N-to-N, 2 N-to-1 |

  `mapping_origin` is `mapped` for every row in both — the evidence tiers live in
  `mapping_status`, so a caption must name the column, not the word. Why BANC
  carries one extra row at the same 21 source types is not established here.
- **Viewer HTML (4 files, 1.7 MB total, ignored):**
  `mapping_network_type_*` = "Auto type mapping bridges";
  `mapping_network_linker_*` = "Neural Pathway Network — Selected Paths".
  Regenerable in kind from the same tab, but not from the same build.
- **Tracked:** the two CSVs, force-added under AGENTS.md §3's small-essential-table
  exception — they are the only versioned copy of a 2026-09-10 snapshot that the
  pipeline has since moved past.
- **Captioning warning:** this predates the `matched` → `best` rename and the
  current TM VEV vocabulary. Quote it as a historical snapshot, never as the
  output of the present pipeline.

**Census before the old folder was removed:** 6/6 files byte-identical by
`shasum -a 256`; all 9 tracked paths of `clock-connectome@5b4288a` accounted for
(rules text rewritten for this repo, index templates carried over).

## Decisions and next steps

1. `background_research/article_plan/` **stays where it is** — the clock-motif
   scripts (`article_plan/analysis/`) and the structure drafts are not migrated,
   so this repo does not fork them; new analysis starts here and reads DROCAT.
2. No remote is configured: this lives on this machine only.
3. Next: write `analysis/01_*.py` for the first figure that needs a fresh run,
   and let its record carry the first clean `provenance.json` (dirty flag false,
   once DROCAT's outstanding work is committed).

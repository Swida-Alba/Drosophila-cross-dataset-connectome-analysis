# `AGENTS.md` size budget

Rules that keep this workspace answerable. `AGENTS.md` is injected into **every** request, so its
size is not a style concern — past a limit it silently breaks the whole workspace.

## The measured facts

| Fact | Value | Where it comes from |
| --- | --- | --- |
| Policy byte cap for project docs | 32,768 B | `agents_md_size_policy`, `projectDocMaxBytes` default in the Qoder worker runtime |
| Cap override actually received | none — `threshold_source: "default"` | no `agents_md_size_policy received` line in any run log |
| `AGENTS.md` size before the split | **189,621 B** (1,027 lines, 27,494 words) | 2026-10-11, this workspace |
| Overshoot | 5.8× the cap | 189,621 / 32,768 |
| Behaviour on overshoot | warn only, inject whole | the warning is emitted with `truncated: false` hardcoded |
| Result | `HTTP 413 Request Entity Too Large` on the **first** request of every session in this workspace | run `2026-10-11T22-02-45`, session `66aff102` |
| Effect on compaction | `/compact` fails the same way | the `-fork-compact` request carries the same oversized prefix |

Only this workspace was affected: it held the repo's only `AGENTS.md`, and every other workspace
session logged zero first-request 413s.

## Why the budget is 24,000 bytes and not 32,768

The cap is on the file alone, but the 413 is on the **whole request body**, which also carries the
system prompt, the tool schemas, the skill listing and the conversation. The file is the part under
our control, so it must leave room for the rest. 24,000 B keeps ~27% headroom below the cap and
covers the growth of the always-on sections without a re-split.

## What lives where

- `AGENTS.md` — invariants that must apply to every edit: the source population, mandatory tooling,
  data rules, analysis-script rules, records rules, git rules, this budget, and a compact index of
  operations with their numbers.
- `docs/rules/*.md` — everything that is reference material rather than a rule: repository layout,
  the full reusable-operations runbook, reproducibility state, resolved data caveats, this document.

Read a `docs/rules/` file when its pointer in `AGENTS.md` says to. They are not loaded automatically.

## Verification a move lost nothing

A split must be provably lossless. Check the multiset of original lines, not the prose:

```sh
# 1. Every original line still exists somewhere.
git show HEAD:AGENTS.md | sort > /tmp/orig.txt
{ cat AGENTS.md; cat docs/rules/*.md; } | sort > /tmp/now.txt
comm -23 /tmp/orig.txt /tmp/now.txt        # must print nothing: no lost line

# 2. Structural census of the moved sections.
git show HEAD:AGENTS.md | grep -c '^|'     # table rows before
grep -c '^|' docs/rules/reusable-operations.md AGENTS.md   # rows after, per file

# 3. Headings.
git show HEAD:AGENTS.md | grep -c '^#'
grep -h -c '^#' AGENTS.md docs/rules/*.md | awk '{s+=$1} END {print s}'

# 4. Budget.
wc -c AGENTS.md                            # must be < 24000
```

Line counts and heading counts must both be reconciled — a moved section that re-emits its heading
in the doc file and keeps a pointer heading in `AGENTS.md` legitimately adds heading lines, so
reconcile against the expected delta rather than demanding equality.

## If a session in this workspace stops answering

1. `wc -c AGENTS.md` — if it is over 24,000, that is the cause; move detail out before anything else.
2. Confirm in the log rather than assuming:
   `grep -l "error_status=413" ~/.qoder-cn/logs/runs/*/qodercli.log | tail -3`, then check whether the
   failing turn has `history_length=0` — a first-request 413 means injected overhead, not a long chat.
3. `/compact` will **not** help while `AGENTS.md` is oversized; fix the file first.

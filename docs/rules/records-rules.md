# Records rules — detail

Moved verbatim from `AGENTS.md` §5 on 2026-10-29 to keep `AGENTS.md` under its
24,000-byte budget. The rules remain in force.

## Deliverables are not records

- Deliverables are not records: the deck and its previews go to `figures/` (newest
  only; `05` supersedes the previous set into `archive/`), cropped cells and other
  regenerable intermediates go to `data/processed/`, and neither inflates a record
  folder.

## `article_keynotes.md` is user-owned

`article_keynotes.md` at the repository root is the user's article notebook for
important technical and article notes. Agents may read it freely, but must not
create it, append to it, edit it, reformat it, or synchronize it from records,
figures or analysis output unless the current request explicitly tells them to
change that file. Analysis runs write their documentation under `records/`; they
never update `article_keynotes.md` automatically.

When the user does ask for a notes change, two rules apply (user, 2026-10-30):
"use precise and simplified words to keep the file short and condensed";
"always cite the user's original wording." Quote the user's wording verbatim for
any claim or decision they gave; do not replace it with a paraphrase.

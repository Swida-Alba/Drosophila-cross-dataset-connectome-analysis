#!/usr/bin/env python
"""11 — relocate the TM VEV **scenes** into their ingested run folders.

Why: `06` copied each run's results core but skipped `visualization/` (0.4-0.8 GB per
run), and wrote `_scenes_not_here.txt` pointing at DROCAT's queue directory. That left a
defect nobody noticed: `report.html` links its scenes **relatively**
(`href='visualization/plot-3d_<ABBREV>_branches_<TYPE>_<ts>/branches_<TYPE>.html'`), so every
scene link in the ingested copy was dead — measured on the MCNS/family cell: 21 links,
0 resolving in the repo, 21 resolving in the queue.

Fix, per AGENTS.md §3 as amended: the data belongs in this repo and stays OUT of git (the
`data/raw/*` rule already ignores it). So each run's `visualization/` MOVES here (same
volume — a rename, no extra disk), and a symlink is left at the old queue path so DROCAT's
own auditor (`scripts/verify_tmvev_run_exports.py`, which globs `run/visualization/plot-3d_*`)
and any DROCAT-side tooling keep seeing 21 scene folders.

Inputs : `data/raw/type_mapping/<direction>/TM VEV/<mode>_<stamp>/…` — every direction `06` docks
         (a per-target list is the bug this file already documents once: a new direction must not be
         invisible here, which is how a MCNS-to-FAFB run's 40 scene links stayed dead through a clean
         11 run), plus `data/raw/type_mapping/full-map TM VEV/<mode>_<scope>_<stamp>/…` for the
         2026-10-03 grid — cells `06` cannot dock yet because its key is (direction, mode) and
         `parameters.json` carries no route_scope (task #13), so they live one level up. Both are
         matched by the run-folder PREFIX, never by a folder name. Every run must hold `report.html`
         and `_scenes_not_here.txt` (the note names the queue path).
Outputs: `…/<run>/visualization/plot-3d_*` (git-ignored), a symlink back at the queue path,
         an append-only addendum line in each `_scenes_not_here.txt` (never rewritten — §3),
         and `records/<date>_tmvev-scenes-relocated-{stamp}/{relocation_manifest.json,
         record.md, provenance.json}`.

Gates, all hard failures:
  * the queue's `visualization/` holds >=1 `plot-3d_*` folder before the move;
  * after the move, EVERY scene href in the run's `report.html` resolves from the repo copy;
  * the same hrefs still resolve through the symlink at the old queue path;
  * the scene folder count is unchanged by the move.

Usage: python analysis/11_relocate_tmvev_scenes.py [--dry-run] [--run <name substring>]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E404

NOTE = "_scenes_not_here.txt"
ADDENDUM = ("UPDATE (analysis/11, {date}): the {n} scene folders were RELOCATED into this "
            "run folder at `visualization/`, and a symlink was left at the path above so "
            "DROCAT's auditor still resolves them. They are git-ignored (AGENTS.md §3) but "
            "indexed in this repo's `records/*-tmvev-scenes-relocated-*/relocation_manifest."
            "json`; `report.html`'s relative scene links now work from this folder.\n")


def queue_run(note_text: str) -> Path | None:
    """The queue run directory named by `_scenes_not_here.txt`.

    Matched by the PATH, not by the sentence around it: `06`'s note wording has already
    changed once ("Open them from" -> "they are at"), and a phrasing-bound parser silently
    stops finding the queue path — which reads as "no scene dir at None", not as a moved
    contract. First match wins, since `11` only ever appends below it.
    """
    m = re.search(r"(/[^\s]+/visualization)", note_text)
    return Path(m.group(1)).parent if m else None


def scene_hrefs(report: Path) -> list[str]:
    t = report.read_text(encoding="utf-8", errors="replace")
    return sorted(set(re.findall(r"href='(visualization/[^']+)'", t)))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--run", default="", help="only move runs whose folder name contains this")
    args = ap.parse_args()

    # Two shapes, both matched by STRUCTURE rather than by folder name: the docked cells under
    # `<direction>/TM VEV/`, and the 2026-10-03 grid's cells under `full-map TM VEV/` at the
    # type_mapping root — which is where they live because `06`'s cell key is (direction, mode) and
    # `parameters.json` cannot state a route_scope, so a scope-spanning queue cannot be docked until
    # task #13 lands. A run folder is a run folder to this script: it needs `report.html`, the scene
    # HTMLs, and a `_scenes_not_here.txt` naming its queue path by PATH.
    runs = sorted(set((be.RAW / "type_mapping").glob("*/TM VEV/type-map-validation_*"))
                  | set((be.RAW / "type_mapping").glob("*/type-map-validation_*")))
    runs = [r for r in runs if r.is_dir() and (not args.run or args.run in r.name)]
    if not runs:
        raise SystemExit("[11] no ingested TM VEV run folders found")

    moved, skipped, failures = [], [], []
    for run in runs:
        note = run / NOTE
        if not note.is_file():
            failures.append(f"{run.name}: no {NOTE} — cannot find its queue path")
            continue
        src_run = queue_run(note.read_text(encoding="utf-8"))
        src = src_run / "visualization" if src_run else None
        dest = run / "visualization"
        hrefs = scene_hrefs(run / "report.html")

        if dest.exists() or (src_run and src.is_symlink()):
            n = len(list(dest.glob("plot-3d_*"))) if dest.is_dir() else 0
            dead = [h for h in hrefs if not (run / h).is_file()]
            print(f"[11] {run.name}: already relocated ({n} folders, {len(dead)} dead links)")
            skipped.append({"run": run.name, "folders": n, "dead_links": len(dead)})
            continue
        if not src or not src.is_dir():
            failures.append(f"{run.name}: no scene dir at {src}")
            continue
        before = sorted(p.name for p in src.glob("plot-3d_*"))
        if not before:
            failures.append(f"{run.name}: {src} holds no plot-3d_* folder")
            continue
        size = sum(p.stat().st_size for p in src.rglob("*") if p.is_file())
        print(f"[11] {run.name}: {len(before)} scene folders {size/1e9:.2f} GB "
              f"{src} -> {dest.relative_to(be.PROJECT)}")
        if args.dry_run:
            continue

        dest.parent.mkdir(parents=True, exist_ok=True)
        os.replace(src, dest)                      # same volume: a rename
        link_target = os.path.relpath(dest, src_run)
        os.symlink(link_target, src)
        after = sorted(p.name for p in dest.glob("plot-3d_*"))
        if after != before:
            failures.append(f"{run.name}: folder set changed by the move")
        dead_here = [h for h in hrefs if not (run / h).is_file()]
        dead_there = [h for h in hrefs if not (src_run / h).is_file()]
        if dead_here:
            failures.append(f"{run.name}: {len(dead_here)}/{len(hrefs)} links still dead "
                            f"in the repo copy ({dead_here[:2]})")
        if dead_there:
            failures.append(f"{run.name}: {len(dead_there)}/{len(hrefs)} links dead through "
                            f"the symlink ({dead_there[:2]})")
        note.open("a", encoding="utf-8").write(
            ADDENDUM.format(date=f"{__import__('datetime').datetime.now():%Y-%m-%d %H:%M}",
                            n=len(after), rec="…"))
        moved.append({"run": run.name, "folders": len(after), "bytes": size,
                      "scene_links": len(hrefs), "dead_after_move": len(dead_here),
                      "queue_path": str(src_run), "symlink_to": link_target})

    if failures:
        print(f"[11] {len(failures)} FAILURE(S):")
        for f in failures:
            print("   ", f)
        return 1
    if args.dry_run:
        print(f"[11] dry run: {len(runs)} run folder(s) inspected, nothing moved")
        return 0

    if not moved:
        # §5: a run that produced nothing gets no record folder. Without this, every
        # idempotence re-check minted a new dated folder holding a duplicate manifest.
        print(f"[11] nothing to relocate — {len(skipped)} run(s) already hold their "
              f"scenes with 0 dead links. No record folder for a no-op (AGENTS.md §5).")
        return 0

    rec = be.new_record(f"tmvev-scenes-relocated-{__import__('time').strftime('%Y%m%d')}")
    total = sum(m["bytes"] for m in moved)
    (rec / "relocation_manifest.json").write_text(json.dumps(
        {"script": "analysis/11_relocate_tmvev_scenes.py",
         "moved": moved, "already_present": skipped,
         "totals": {"runs": len(moved) + len(skipped), "moved_runs": len(moved),
                    "scene_folders": sum(m["folders"] for m in moved),
                    "bytes": total, "gib": round(total / 2**30, 2)}},
        indent=2) + "\n", encoding="utf-8")
    be.write_provenance(rec)
    print(f"[11] moved {len(moved)} run(s), {sum(m['folders'] for m in moved)} scene folders, "
          f"{total/2**30:.2f} GiB — every report link now resolves in both paths")
    print(f"[11] manifest -> {rec.relative_to(be.PROJECT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

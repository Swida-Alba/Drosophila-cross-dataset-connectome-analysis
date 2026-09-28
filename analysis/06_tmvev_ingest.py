"""Ingest TM VEV run folders into `data/raw/type_mapping/<direction>/TM VEV/`.

Question: the type mapper's claim set (AGENTS.md §0, §9) is a *proposal*; what does
bodyId-level validation say about it? `scripts/RunMappingValidation.py` answers that,
but it writes into DROCAT's `local_data/`, which is disposable by design. This script
copies each finished run's **results core** into this repo so the article's claims
rest on versioned evidence.

Inputs : a queue directory produced by
         `scripts/maintenance/run_tmvev_matrix.sh` (default
         `<DROCAT>/local_data/tmvev-clock-matrix-20260928`), holding
         `type-map-validation_FAFB_to_{MCNS,BANC}_<stamp>/` run folders.
Outputs: `data/raw/type_mapping/FAFB-to-{MCNS,BANC}/TM VEV/<target>_<mode>_<stamp>/` —
         the queue's run folder name with `validation_mode` inserted before its
         timestamp, because four cells of one direction otherwise sit side by side
         distinguishable only by stamp (scenes and `local_data/` keep DROCAT's own
         unlabelled name, and each run folder says so) —
         every file of the run EXCEPT `visualization/` (the 3D scene HTMLs are
         400-590 MB per run), plus
         `records/<date>_tmvev-ingest-<queue>/ingest_manifest.json` + provenance.

         **Run `analysis/11_relocate_tmvev_scenes.py` immediately after this script.**
         `report.html` links its scenes RELATIVELY (`href='visualization/plot-3d_…'`), so a
         core-only copy leaves every scene link in the ingested report dead — silently, with
         no error from any tool. `11` moves the scenes into the run folder (git-ignored, per
         AGENTS.md §3) and leaves a symlink at the queue path so DROCAT's auditor still
         resolves them, asserting that every href works from both places.

Rules enforced here, from AGENTS.md §3: append-only raw data (a run folder is never
edited in place), and newest only — one run per (target, mode) cell lives in the main
tree, and the run it replaces moves to `archive/` rather than being overwritten.

DROCAT version: read per run from its own `parameters.json -> input_fingerprint`
(git_rev + git_dirty), because a queue runs against the live worktree and a sibling
commit mid-queue splits the matrix across revs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

RUN_PREFIX = "type-map-validation_"
#: The one part of a run folder too large to version; referenced, never copied.
SKIP_SUBDIRS = ("visualization",)
#: A run is only ingestable once its own telemetry says it closed.
DONE_EVENT = '"event": "run_done"'


def sha1(path: Path) -> str:
    return hashlib.sha1(path.read_bytes()).hexdigest()


def discover(queue: Path) -> list[Path]:
    runs = [p for p in sorted(queue.iterdir())
            if p.is_dir() and p.name.startswith(RUN_PREFIX)]
    out = []
    for run in runs:
        progress = run / "pipeline_progress.jsonl"
        if not progress.is_file() or DONE_EVENT not in progress.read_text(
                encoding="utf-8", errors="replace"):
            print(f"[06] skip {run.name}: no run_done event, so the run is still "
                  f"writing or died mid-stage")
            continue
        out.append(run)
    return out


def describe(run: Path) -> dict:
    params = json.loads((run / "parameters.json").read_text(encoding="utf-8"))
    fp = params.get("input_fingerprint") or {}
    elapsed = None
    for line in (run / "pipeline_progress.jsonl").read_text(
            encoding="utf-8").splitlines()[::-1]:
        if DONE_EVENT in line:
            elapsed = json.loads(line).get("elapsed_s")
            break
    target = params["target_dataset"]
    short = "MCNS" if "male-cns" in target else "BANC" if "banc" in target else None
    if short is None:
        raise SystemExit(f"[06] {run.name}: target {target!r} has no direction "
                         f"folder in this repo — extend 06 rather than guessing one")
    # The store identity, not just the code identity. A ladder is only comparable when the
    # scanned universe and the mapper snapshot are identical; git_rev alone hid a mid-queue
    # store growth on the 09-28 BANC matrix (102144 -> 102145, snapshot +2.09 MB), which read
    # as a window-cut defect until it was measured (DROCAT-side I-3, refuted by cb1221a).
    snap = fp.get("mapper_snapshot") or {}
    store = {"scanned_target_universe": fp.get("scanned_target_universe"),
             "target_vectors_built": fp.get("target_vectors_built"),
             "mapper_snapshot_bytes": snap.get("bytes"),
             "mapper_snapshot_mtime_s": snap.get("mtime_s")}
    return {"run": run.name, "short": short, "target": target,
            "mode": params["validation_mode"], "label": params.get("run_label"),
            "elapsed_s": elapsed, "git_rev": fp.get("git_rev"),
            "git_dirty": fp.get("git_dirty"), "store": store}


def core_files(run: Path) -> list[Path]:
    return [p for p in sorted(run.rglob("*"))
            if p.is_file() and not any(part in SKIP_SUBDIRS
                                       for part in p.relative_to(run).parts)]


def mode_of_live(folder: Path) -> str | None:
    """Which cell a run folder already in `TM VEV/` belongs to."""
    params = folder / "parameters.json"
    if not params.is_file():
        return None
    try:
        return json.loads(params.read_text(encoding="utf-8"))["validation_mode"]
    except (json.JSONDecodeError, KeyError):
        return None


#: DROCAT names a run `…_<target>_<YYYYMMDD>_<HHMMSS>` and keeps its mode only inside
#: `parameters.json`, so four cells of one direction sit side by side distinguishable by
#: nothing but the timestamp. Locally the mode goes into the folder name, before the stamp.
STAMP_RE = re.compile(r"_(\d{8}_\d{6})$")


def stamp_of(name: str) -> str:
    """The trailing `YYYYMMDD_HHMMSS` of a run folder name, or '' if it has none."""
    m = STAMP_RE.search(name)
    return m.group(1) if m else ""


def labelled(run_name: str, mode: str) -> str:
    """`…_MCNS_20260928_011922` + `restrictive` -> `…_MCNS_restrictive_20260928_011922`.

    Idempotent, and it leaves a name alone if no stamp is present, so a DROCAT-side name
    (which is what `--queue` holds) never gets a label appended twice or out of order.
    """
    if f"_{mode}_" in run_name:
        return run_name
    stamp = stamp_of(run_name)
    if not stamp:
        return run_name
    return f"{run_name[:len(run_name) - len(stamp) - 1]}_{mode}_{stamp}"


def archive_cell(dest_root: Path, keep: str, mode: str) -> list[Path]:
    """Move the PREVIOUS run of this one cell aside (AGENTS.md §3, newest only).

    Only same-mode folders move: the other cells of the same direction live beside
    this one and are not superseded by it. The archive path mirrors `data/raw/` as
    `data_raw/` (what the ignore rule keys on) and carries a time component, so a
    second supersede cannot land on the first one's directory — `Path.replace` on a
    non-empty target directory raises, which is exactly what a date-only path did.
    """
    moved = []
    for existing in sorted(dest_root.glob(f"{RUN_PREFIX}*")):
        if not existing.is_dir() or existing.name == keep:
            continue
        if mode_of_live(existing) != mode:
            continue
        mirrored = (Path("data_raw") / existing.relative_to(be.RAW).parent.parent.name
                    / dest_root.name / existing.name)
        target = (be.ARCHIVE / f"{datetime.now():%Y-%m-%d}_pre-{stamp_of(keep) or keep[-15:]}"
                  / datetime.now().strftime("%H%M%S") / mirrored)
        target.parent.mkdir(parents=True, exist_ok=True)
        existing.replace(target)
        moved.append(target)
    return moved


def already_ingested(src: Path, dest: Path, files: list[Path]) -> bool:
    """True when `dest` holds byte-for-byte this run's results core already."""
    if not (dest / "_scenes_not_here.txt").is_file():
        return False
    for f in files:
        out = dest / f.relative_to(src)
        if not out.is_file() or sha1(f) != sha1(out):
            return False
    return True


def scene_note(src: Path) -> str:
    """Where the scenes are, counted the way DROCAT writes them: one FOLDER per
    parent type, each holding its HTML — a depth-1 `*.html` glob finds none."""
    viz = src / "visualization"
    scenes = sorted(viz.rglob("*.html")) if viz.is_dir() else []
    size = sum(p.stat().st_size for p in viz.rglob("*")) if viz.is_dir() else 0
    if not scenes:
        return ("visualization/ holds no scene HTML: this run rendered none "
                "(--no-visualize) or had no parents to render. Nothing to open.\n")
    return (f"visualization/ — {len(scenes)} scene HTMLs in {len(sorted(p.parent for p in scenes))} "
            f"per-parent folders, {size / 1e6:.0f} MB — NOT copied by 06 (AGENTS.md §3 caps a "
            f"committed file at 100 MB). Run `analysis/11_relocate_tmvev_scenes.py` to move them "
            f"into THIS folder, where report.html's relative links resolve.\n"
            f"Until then they are at {viz} — serve the folder "
            f"(`python3 -m http.server 8791` there) rather than file:// links, which macOS "
            f"TCC can deny on these pages.\n"
            f"This folder is DROCAT's `{src.name}` with the mode inserted before the timestamp "
            f"(AGENTS.md §3: the four cells of a direction otherwise differ only by stamp); "
            f"`parameters.json -> validation_mode` is the authority.\n")




def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--queue", default="local_data/tmvev-clock-matrix-20260928",
                    help="run folder directory, relative to DROCAT or absolute")
    ap.add_argument("--dry-run", action="store_true",
                    help="report what would be copied without writing")
    args = ap.parse_args()

    queue = Path(args.queue)
    if not queue.is_absolute():
        queue = be.DROCAT / args.queue
    if not queue.is_dir():
        raise SystemExit(f"[06] no queue at {queue}")

    runs = [describe(r) for r in discover(queue)]
    if not runs:
        raise SystemExit("[06] no completed run in the queue")
    by_cell: dict[tuple[str, str], list[dict]] = {}
    for info in runs:
        by_cell.setdefault((info["short"], info["mode"]), []).append(info)
    print(f"[06] {len(runs)} completed run(s) over {len(by_cell)} cell(s): "
          + ", ".join(f"{s}/{m}" for s, m in sorted(by_cell)))

    if args.dry_run:
        for (short, mode), group in sorted(by_cell.items()):
            newest = max(group, key=lambda i: i["run"])
            files = core_files(queue / newest["run"])
            print(f"[06] would copy {short}/{mode} = {newest['run']} "
                  f"({len(group)} candidate(s)): {len(files)} files, "
                  f"{sum(f.stat().st_size for f in files) / 1e6:.1f} MB")
        return 0

    record = be.new_record(f"tmvev-ingest-{queue.name}")
    written: dict[str, dict] = {}
    for (short, mode), group in sorted(by_cell.items()):
        group.sort(key=lambda i: i["run"])
        newest, dropped = group[-1], group[:-1]
        src = queue / newest["run"]
        dest_root = be.RAW / "type_mapping" / f"FAFB-to-{short}" / "TM VEV"
        dest_root.mkdir(parents=True, exist_ok=True)
        keep = labelled(newest["run"], mode)
        dest = dest_root / keep

        # Newness is the STAMP, not a string comparison: a labelled live folder and an
        # unlabelled queue name differ at the mode token, and `restrictive` > `20260928`
        # lexically — comparing whole names would make every live run look "ahead".
        mine = stamp_of(newest["run"])
        ahead = [d for d in dest_root.glob(f"{RUN_PREFIX}*")
                 if d.is_dir() and mode_of_live(d) == mode and stamp_of(d.name) > mine]
        if ahead:
            print(f"[06] {short}/{mode}: live run(s) "
                  f"{', '.join(sorted(d.name for d in ahead))} are NEWER than this "
                  f"queue's {newest['run']} — refusing to downgrade the cell. "
                  f"Ingest the newer queue instead.")
            continue
        if dropped:
            print(f"[06] {short}/{mode}: {len(dropped)} run(s) in this queue for one "
                  f"cell; newest wins, {', '.join(i['run'] for i in dropped)} not "
                  f"ingested (they stay in {queue.name})")

        files = core_files(src)
        total = sum(f.stat().st_size for f in files)
        if already_ingested(src, dest, files):
            written[newest["run"]] = {**newest, "files": len(files), "bytes": total,
                                      "dest": str(dest.relative_to(be.PROJECT)),
                                      "superseded": [], "verified_only": True}
            print(f"[06] {short}/{mode}: {newest['run']} already ingested, "
                  f"{len(files)} files re-hashed clean")
            continue
        superseded = [str(p.relative_to(be.PROJECT))
                      for p in archive_cell(dest_root, keep, mode)]
        dest.mkdir(parents=True, exist_ok=True)
        bad = []
        for f in files:
            out = dest / f.relative_to(src)
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, out)
            if sha1(f) != sha1(out):
                bad.append(str(f.relative_to(src)))
        if bad:
            raise SystemExit(f"[06] {newest['run']}: {len(bad)} copied file(s) do not "
                             f"match their source: {bad[:3]}")
        (dest / "_scenes_not_here.txt").write_text(scene_note(src), encoding="utf-8")
        written[newest["run"]] = {**newest, "files": len(files), "bytes": total,
                                  "dest": str(dest.relative_to(be.PROJECT)),
                                  "superseded": superseded}
        print(f"[06] {short}/{mode}: {len(files)} files {total / 1e6:.1f} MB -> "
              f"{dest.relative_to(be.PROJECT)}  "
              f"[{newest['git_rev']}{' dirty' if newest['git_dirty'] else ' clean'}] "
              f"{newest['elapsed_s']} s"
              + (f"  superseded {len(superseded)}" if superseded else ""))

    revs = sorted({(w["git_rev"], bool(w["git_dirty"])) for w in written.values()})
    # A cell is comparable only against cells sharing its store. Report per target volume which
    # distinct stores the ingested runs actually ran on.
    by_store: dict[str, dict] = {}
    for w in written.values():
        by_store.setdefault(w["short"], []).append(
            (json.dumps(w.get("store"), sort_keys=True), w["mode"]))
    store_drift = {}
    for short, pairs in sorted(by_store.items()):
        seen = sorted({p[0] for p in pairs})
        if len(seen) > 1:
            store_drift[short] = seen
            print(f"[06] ⚠ {short}: the ingested cells ran against {len(seen)} different "
                  f"stores — " + "; ".join(f"{m}: {s}" for s, m in pairs)
                  + ". Ladder invariants (family ⊆ aggressive) are NOT comparable across "
                  "those cells; read them as different measurements, not as a code change.")
    copied = [w for w in written.values() if not w.get("verified_only")]
    if not copied:
        record.rmdir()
        print("[06] nothing copied — "
              + (f"{len(written)} cell(s) re-hashed clean, so the store census printed above "
                 "lives only on stdout and in the record that actually copied"
                 if written else
                 "every cell already holds a newer run")
              + ". No record folder for a run that produced nothing (AGENTS.md §5).")
        return 0 if written else 1
    manifest = {"queue": str(queue), "runs": written,
                "cells": sorted(f"{s}/{m}" for s, m in by_cell),
                "distinct_trees": [{"git_rev": r, "dirty": d} for r, d in revs],
                "store_drift": store_drift}
    (record / "ingest_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[06] record -> {record.relative_to(be.PROJECT)} "
          f"({len(written)} runs, {len(revs)} distinct DROCAT tree(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())

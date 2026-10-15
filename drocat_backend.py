"""The only module in this repo that knows where DROCAT lives.

DROCAT (the parent checkout) owns every pipeline module, dataset table and
cache. Import through here instead of hardcoding paths in each analysis script.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path


def _find_drocat() -> Path:
    override = os.environ.get("DROCAT_ROOT")
    root = (
        Path(override).expanduser().resolve() if override else Path(__file__).resolve().parents[1]
    )
    if not (root / "src" / "comparison" / "mapping_validation.py").is_file():
        raise RuntimeError(
            f"{root} is not a DROCAT checkout; set DROCAT_ROOT to the clone that has src/"
        )
    return root


DROCAT = _find_drocat()
SRC = DROCAT / "src"
SCRIPTS = DROCAT / "scripts"
DATASETS = DROCAT / "datasets"
CACHE = DROCAT / "cache"
NEURON_INDEXES = DROCAT / "neuron_indexes"
DOCS = DROCAT / "docs"

#: The visualization subproject behind UI > Visualization: Net-Viz's `VisualizePath` and
#: skeleton's `VisualizeSkeleton` live here, and DROCAT's own runner prepends this exact
#: directory to `sys.path` when it launches those tabs (`ui/runner.py:24 VISPATH_DIR`).
#: Resolved here because §1 lets no other module in this repo know a DROCAT path.
VISPATH = DROCAT / "vispath-subproject" / "src"

PROJECT = Path(__file__).resolve().parent
ANALYSIS = PROJECT / "analysis"
RAW = PROJECT / "data" / "raw"
PROCESSED = PROJECT / "data" / "processed"
USER_DATA = PROJECT / "user_data"
RECORDS = PROJECT / "records"

#: The cross-dataset type-mapping tree — `<direction>/type_mapper_results/`,
#: `<direction>/TM VEV/`, `bridges/` — resolved here once, like DROCAT's own root.
#: It moved out of `data/raw/` on 2026-10-03 because a direction tree is a workspace a
#: script walks (`06`/`11` glob `*/TM VEV/`), not a one-way export drop: `06` re-reads a
#: live cell to refuse a downgrade, `11` re-reads it to relocate scenes, and `23` reads a
#: cell's `parameters.json` as an input. Records written before the move cite the former
#: path; `records/README.md` carries the redirect.
TYPE_MAPPING = PROJECT / "data" / "type_mapping"

#: Which pipeline produced the groups behind a plate. Namespaces every derived
#: artifact, because the TM VEV version of the same plots will carry validated
#: groups rather than the type mapper's claim sets.
PRODUCER = "type_mapper"
FIGURES = PROJECT / "figures"
ARCHIVE = PROJECT / "archive"


def new_record(topic: str) -> Path:
    """Create this run's records/<YYYY-MM-DD_topic>/ folder (AGENTS.md §5)."""
    folder = RECORDS / f"{datetime.now():%Y-%m-%d}_{topic}"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def preserve_prior_manifest(record: Path, name: str = "run_manifest.json",
                            tag: str = "") -> dict | None:
    """Move a same-folder manifest aside before this run overwrites it, and say what was there.

    `new_record()` keys a folder on date + topic, so a second run of one script on one day
    legitimately lands in the same folder — and the first run's manifest then vanishes with no
    trace, leaving a folder that holds the bytes of two passes while describing only the newer one.
    Measured 2026-10-10, when `52`'s fifth pass replaced its fourth-pass manifest; §5 allows a
    record to be UPDATED and forbids implying the earlier run never happened. The prior file is kept
    beside the new one under the stamp it describes, and its digest and mtime come back for the new
    manifest to publish as `same_folder_previous_run`.
    """
    f = Path(record) / name
    if not f.is_file():
        return None
    try:
        prior = json.loads(f.read_text(encoding="utf-8"))
        stamp = (prior.get("stamp") or str(prior.get("written_at") or "")[:19]
                 .replace("-", "").replace(":", "").replace("T", "_")
                 or str(prior.get("finished_at") or "")[:19]
                 .replace("-", "").replace(":", "").replace("T", "_") or "unknown")
    except (ValueError, OSError):
        stamp = "unreadable"
    stat = f.stat()
    stem = f"{f.stem}-{stamp}{('-' + tag) if tag else ''}"
    # A third pass of one stamp in one day would otherwise land on the sidecar the second pass
    # preserved and destroy it, which is the defect this helper exists to prevent. The name is
    # unique per PRESERVATION, not per stamp.
    prior, n = f.parent / f"{stem}{f.suffix}", 1
    while prior.exists():
        n += 1
        prior = f.parent / f"{stem}-{n}{f.suffix}"
    f.replace(prior)
    return {"preserved_as": prior.name, "sha256": hashlib.sha256(prior.read_bytes()).hexdigest(),
            "bytes": stat.st_size, "mtime_s": stat.st_mtime, "stamp": stamp}


def output_root() -> Path:
    # DROCAT's own per-tab setting; hardcoding it here would drift on the Windows box.
    cfg = DROCAT / "ui" / "local_config.json"
    if cfg.is_file():
        return Path(json.loads(cfg.read_text(encoding="utf-8"))["default_output_dir"])
    return DROCAT


def use_drocat() -> None:
    """Match the sys.path setup of DROCAT's scripts/ so `from comparison...` works."""
    for path in (str(DROCAT), str(SRC)):
        if path not in sys.path:
            sys.path.insert(0, path)


def provenance() -> dict:
    """State to record beside every artifact. dirty=True means the numbers in the
    run tie to no commit, so re-run after DROCAT is committed before quoting."""

    def git(*args: str) -> str:
        run = subprocess.run(
            ("git", "-C", str(DROCAT), *args), capture_output=True, text=True, check=False
        )
        return run.stdout.strip()

    return {
        "drocat_sha": git("rev-parse", "HEAD"),
        "drocat_branch": git("rev-parse", "--abbrev-ref", "HEAD"),
        "drocat_dirty": bool(git("status", "--porcelain")),
        "data_root": str(output_root()),
        "python": sys.executable,
    }


def write_provenance(folder: Path) -> Path:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / "provenance.json"
    out.write_text(json.dumps(provenance(), indent=2) + "\n", encoding="utf-8")
    return out


def archive_superseded_all(paths) -> list:
    """Move a GROUP of files aside into ONE timestamped archive folder.

    `archive_superseded()` stamps its folder from `datetime.now()` at call time, so two
    successive calls that straddle a second boundary land in two different `<HHMMSS>`
    folders. A superseded view and the `-layout-bak.json` that describes that generation
    are one arrangement, and `41.archive_prior_generations()` retires them together — the
    record then cites one folder for one generation instead of two that may differ by a
    second (AGENTS.md §3: archive, never overwrite)."""
    files = [Path(p) for p in paths if Path(p).is_file()]
    if not files:
        return []
    now = datetime.now()
    stamp_dir = ARCHIVE / f"{now:%Y-%m-%d}_superseded" / now.strftime("%H%M%S")
    moved = []
    for path in files:
        target_dir = stamp_dir / path.parent.relative_to(PROJECT)
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / path.name
        path.replace(target)
        moved.append(target)
    return moved


def archive_superseded(path: Path) -> Path | None:
    """Move an existing deliverable aside instead of overwriting it (AGENTS.md §3).

    Main folders keep the newest file under its plain name; the previous one goes
    to archive/<date>_superseded/ so a re-run never silently destroys a figure.
    The path rule itself lives in `archive_superseded_all()`, of which one file is a
    group of one — so a single call still gets the time component that keeps two
    successive supersedes from landing on one path and clobbering each other."""
    moved = archive_superseded_all([path])
    return moved[0] if moved else None

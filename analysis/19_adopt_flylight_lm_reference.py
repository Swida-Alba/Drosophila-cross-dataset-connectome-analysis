#!/usr/bin/env python
"""19: adopt a DROCAT FlyLight image-download run folder into this repo, labelled and verified.

Question
    A FlyLight confocal download (DROCAT's *FlyLight Image Download* tab, `line_name=[…]`) is
    reference material for the article, but DROCAT writes it into its own disposable data root
    (`be.output_root()`), where a settings change or a storage cleanup deletes it. This moves the run
    folder into `data/raw/lm_reference/<label>_<line>_<stamp>/`, attaches the curator's label to it,
    and proves the bytes survived the move.

Method
    SHA-256 every source file first, `shutil.move` the folder, re-hash at the destination, and
    **refuse** if the count, any size, or any digest differs. The source path is then replaced by a
    symlink to the repo copy, so DROCAT's own run guide and its Settings -> Storage view still find
    the folder it made (the same device `analysis/11` uses for TM VEV scenes). Nothing inside the run
    folder is written or renamed -- `data/raw/` is append-only (§3) and this is DROCAT's export, not
    this repo's; the label, the census and the citation rule live in the parent README and the record.

    Large by nature: one line's download measured **96 PNG + 136 MB summary PDF = 263 MB**, so the
    folder stays git-ignored like the rest of `data/` (§3), and the PDF could never be committed even
    if it were small (§3's 100 MB rule). What IS committed is the manifest with every digest, because
    that is the only versioned statement of what was adopted.

Inputs
    ``--source`` a ``flylight-downloads_<LINE>_<stamp>`` folder under DROCAT's output root.

Outputs
    ``data/raw/lm_reference/<label>_<LINE>_<stamp>/`` (ignored)
    a symlink back at the source path
    ``records/<date>_flylight-adopt-<line>-<stamp>/{lm_reference_manifest.json, provenance.json}``

Versions
    DROCAT's own file naming is untouched; file names encode slide, sex, zoom, region and driver type
    per the run's ``_UserGuide_please_read_me.html``.
"""
import argparse
import hashlib
import json
import re
import shutil
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

SRC_SHAPE = re.compile(r"^flylight-downloads_(?P<line>.+)_(?P<stamp>\d{8}_\d{6})$")
KIND = re.compile(r"-(?P<kind>JRC[\w.]*-CDM|multichannel_mip|signals_mip)")
SLIDE = re.compile(r"^SS\d+-(?P<collection>\d{8}_\d+_(?P<slide>[A-Z]\d+))-f-(?P<mag>\d+)x-"
                   r"(?P<region>[\w]+)-(?P<driver>[\w]+)")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def census(files):
    kinds, slides = Counter(), Counter()
    for f in files:
        k = KIND.search(f.name)
        kinds[(k.group("kind") if k else "other")] += 1
        s = SLIDE.match(f.name)
        if s:
            slides[(s.group("collection"), s.group("mag"), s.group("region"))] += 1
    return kinds, slides


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--source", required=True, help="the flylight-downloads_<LINE>_<stamp> folder")
    ap.add_argument("--label", required=True,
                    help="the curator's label for what this reference shows, e.g. "
                         "5thsLNv_LNd_morphology_variants")
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--no-link-back", action="store_true",
                    help="do not leave a symlink at the source path (default: leave one, so DROCAT "
                         "still resolves the run folder it wrote)")
    args = ap.parse_args()
    link_back = not args.no_link_back

    src = Path(args.source).expanduser().resolve()
    m = SRC_SHAPE.match(src.name)
    if not m:
        raise SystemExit(f"[19] {src.name!r} is not shaped like flylight-downloads_<LINE>_<stamp>")
    guide = src / "_UserGuide_please_read_me.html"
    if not guide.is_file():
        raise SystemExit(f"[19] no _UserGuide_please_read_me.html in {src} -- is this a DROCAT "
                         f"FlyLight download folder?")
    line, run_stamp = m.group("line"), m.group("stamp")
    # Case is part of the name here: `5thsLNv_LNd6` is matched exactly by every query
    # that uses it, so the sanitizer strips illegal characters and keeps the letters as typed.
    label = re.sub(r"[^\w.]+", "_", args.label).strip("_")

    files = sorted(p for p in src.rglob("*") if p.is_file())
    if not files:
        raise SystemExit(f"[19] {src} holds no files")
    print(f"[19] source {src}")
    print(f"[19] line={line} run stamp={run_stamp} label={label} files={len(files)} "
          f"bytes={sum(f.stat().st_size for f in files):,}")

    before = {str(p.relative_to(src)): (p.stat().st_size, sha256(p)) for p in files}

    dest_root = be.RAW / "lm_reference"
    dest_root.mkdir(parents=True, exist_ok=True)
    dest = dest_root / f"{label}_{line}_{run_stamp}"
    if dest.exists():
        raise SystemExit(f"[19] destination already exists, refusing to overwrite: {dest}")
    shutil.move(str(src), str(dest))

    after = {}
    for p in dest.rglob("*"):
        if p.is_file():
            after[str(p.relative_to(dest))] = (p.stat().st_size, sha256(p))
    missing = sorted(set(before) - set(after))
    added = sorted(set(after) - set(before))
    differ = sorted(k for k in set(before) & set(after) if before[k] != after[k])
    if missing or added or differ:
        raise SystemExit(f"[19] MOVE NOT VERIFIED -- missing {missing[:3]} added {added[:3]} "
                         f"digest-or-size differs {differ[:3]}; the source folder was moved to {dest} "
                         f"and must not be trusted until this is resolved")
    print(f"[19] verified: {len(after)} files, {sum(v[0] for v in after.values()):,} bytes, "
          f"every SHA-256 matches the pre-move digest")

    link = None
    if link_back:
        if src.exists():
            print(f"[19] source path reappeared before the symlink; leaving it alone")
        else:
            src.parent.mkdir(parents=True, exist_ok=True)
            src.symlink_to(dest, target_is_directory=True)
            link = str(src)
            resolves = (src / "_UserGuide_please_read_me.html").is_file()
            print(f"[19] symlink {src} -> {dest}" + ("" if resolves else "  LINK DOES NOT RESOLVE"))
            if not resolves:
                raise SystemExit("[19] the symlink back does not resolve")

    kinds, slides = census([p for p in dest.rglob("*") if p.is_file()])
    record = be.new_record(f"flylight-adopt-{line.lower()}-{run_stamp}")
    man = {
        "stamp": args.stamp, "label": label, "label_as_given": args.label,
        "labelled_by": "user", "line": line,
        "run_stamp": run_stamp, "producer": "DROCAT FlyLight Image Download tab",
        "moved_from": None if link is None else "/Users/apple/Local/connection_data/DROCAT_data/"
                                                 f"flylight-downloads_{line}_{run_stamp}",
        "location": str(dest.relative_to(be.PROJECT)),
        "link_back": link,
        "files": len(after), "bytes": sum(v[0] for v in after.values()),
        "kinds": {k: v for k, v in sorted(kinds.items())},
        "slides": [{"collection": c, "mag": mg, "region": rg, "files": n}
                   for (c, mg, rg), n in sorted(slides.items())],
        "per_file_sha256": {k: {"bytes": v[0], "sha256": v[1]} for k, v in sorted(after.items())},
        "git": "ignored (data/raw); the PDF alone is 136 MB, over AGENTS.md §3's 100 MB rule",
        "verified": {"count_equal": True, "all_digests_match": True},
    }
    (record / "lm_reference_manifest.json").write_text(json.dumps(man, indent=2) + "\n",
                                                       encoding="utf-8")
    be.write_provenance(record)
    print(f"[19] kinds {dict(sorted(kinds.items()))}")
    print(f"[19] collections {len({c for c, _, _ in slides})}, regions "
          f"{sorted({rg for _, _, rg in slides})}")
    print(f"[19] record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

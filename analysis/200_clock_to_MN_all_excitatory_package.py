#!/usr/bin/env python
"""200 - package the strict ACh clock->MN network as a standalone folder.

Question
    Make `data/clock-paths-32types/clock-to-MN_all-excitatory/` a
    self-contained deliverable: the class-grouped, conservation-coloured
    clock -> ACh DN -> leg-MN network from `197`, its tables, the 77 strict
    paths, the interactive page and a hash manifest.

Inputs
    data/clock-paths-32types/aMe12-masking/shared-leg-excitatory-network/
      strict-ACh-clock-DN/direct/{tables,figures}/
      strict-ACh-clock-DN/tables/02_strict_paths.csv

Outputs
    data/clock-paths-32types/clock-to-MN_all-excitatory/
      README.md (kept; not rewritten)
      manifest.json
      tables/01_network_nodes.csv ... 09_summary.csv, 10_strict_paths.csv
      figures/clock-to-MN_all-excitatory_network.html
      figures/clock-to-MN_all-excitatory_network_preview.png
    records/2026-11-02_type_mapper-clock-to-MN-all-excitatory/

Rule
    Copy, do not move; the `197` source stays canonical. The copied page is
    patched only for its title and localStorage key, so it is independent
    of the source page. The manifest hashes every packaged file.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

ROOT = be.PROJECT
E_ROOT = (ROOT / "data" / "clock-paths-32types" / "aMe12-masking"
          / "shared-leg-excitatory-network")
SRC = E_ROOT / "strict-ACh-clock-DN" / "direct"
STRICT_PATHS = E_ROOT / "strict-ACh-clock-DN" / "tables" / "02_strict_paths.csv"
OUT = ROOT / "data" / "clock-paths-32types" / "clock-to-MN_all-excitatory"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
RECORD = be.new_record("type_mapper-clock-to-MN-all-excitatory")

OLD_TITLE = "Strict ACh clock → DN → leg MN classes (conservation)"
NEW_TITLE = "Clock → MN all-excitatory (direct, conservation)"


def fail(msg):
    raise SystemExit(f"[200] {msg}")


def log(*a):
    print("[200]", *a, flush=True)


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def copy(src: Path, dest: Path):
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    if sha256(src) != sha256(dest):
        fail(f"copy mismatch: {dest}")


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    be.preserve_prior_manifest(RECORD)
    if not (OUT / "README.md").is_file():
        fail(f"standalone README missing: {OUT / 'README.md'}")

    src_tables = sorted(SRC.glob("tables/0[1-9]_*.csv"))
    expected = {
        "01_network_nodes.csv": 15,
        "02_network_edges.csv": 31,
        "03_clock_DN_edges.csv": 15,
        "04_DN_legMNclasses_edges.csv": 16,
        "05_DN_summary.csv": 4,
        "06_MN_summary.csv": 25,
        "07_leg_MN_classes.csv": 5,
        "08_conservation_gate.csv": 15,
        "09_summary.csv": 17,
    }
    names = [p.name for p in src_tables]
    if sorted(expected) != sorted(names):
        fail(f"source table set differs: {names}")
    for p in src_tables:
        if sum(1 for _ in open(p, encoding="utf-8")) - 1 != expected[p.name]:
            fail(f"{p.name} row count differs")
        copy(p, TABLES / p.name)
    copy(STRICT_PATHS, TABLES / "10_strict_paths.csv")
    if sum(1 for _ in open(TABLES / "10_strict_paths.csv", encoding="utf-8")) - 1 != 77:
        fail("strict path table is not 77 rows")

    src_page = SRC / "figures" / "strict_ACh_clock_DN_legMNclasses_conservation_network.html"
    src_preview = SRC / "figures" / "strict_ACh_clock_DN_legMNclasses_conservation_network_preview.png"
    if not src_page.is_file() or not src_preview.is_file():
        fail("source page/preview missing")
    dest_page = FIGURES / "clock-to-MN_all-excitatory_network.html"
    copy(src_page, dest_page)
    html = dest_page.read_text(encoding="utf-8")
    if html.count(f"<title>{OLD_TITLE}</title>") != 1:
        fail("source page title anchor missing")
    html = html.replace(f"<title>{OLD_TITLE}</title>",
                        f"<title>{NEW_TITLE}</title>", 1)
    key = f"cytoscape_layout_clock-to-MN_all-excitatory#{datetime.now():%Y%m%d%H%M%S}"
    patched, n = re.subn(
        r"const LAYOUT_STORAGE_KEY = '[^']*';",
        f"const LAYOUT_STORAGE_KEY = '{key}';", html, count=1)
    if n != 1:
        fail("layout storage key anchor missing")
    dest_page.write_text(patched, encoding="utf-8")
    copy(src_preview, FIGURES / "clock-to-MN_all-excitatory_network_preview.png")

    files = {}
    for p in sorted(OUT.rglob("*")):
        if not p.is_file() or p.name == "manifest.json":
            continue
        files[str(p.relative_to(OUT))] = {
            "bytes": p.stat().st_size,
            "sha256": sha256(p),
        }
    manifest = dict(
        script="analysis/200_clock_to_MN_all_excitatory_package.py",
        packaged_at=datetime.now().isoformat(timespec="seconds"),
        source_direct=str(SRC.relative_to(ROOT)),
        source_strict_paths=str(STRICT_PATHS.relative_to(ROOT)),
        counts=dict(
            strict_paths=77,
            clocks=6,
            ACh_DNs=4,
            leg_MN_classes=5,
            MN_types=25,
            clock_DN_edges=15,
            DN_legMNclass_edges=16,
            network_nodes=15,
            network_edges=31,
            ACh_DN_MN_pairs=61,
            MCNS_bodyid_pairs=350,
            BANC_synapses=6601,
            clock_DN_conservation_gate="PASS 15/15",
        ),
        page=str((FIGURES / "clock-to-MN_all-excitatory_network.html").relative_to(ROOT)),
        record=str(RECORD.relative_to(ROOT)),
        files=files,
    )
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (RECORD / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(RECORD)
    log(manifest)
    log("wrote", OUT)


if __name__ == "__main__":
    main()

#!/usr/bin/env python
"""180 — restore the two-row node labels in already-rendered network pages.

Question
    The label fitter that `86` injects into every rendered network keeps a
    collided `MCNS(FAFB)` parenthetical on one row by pinning `text-wrap` to
    `none`. Cytoscape then ignores the label's own newline, so Dm8a/Dm8b
    (`Dm8a` newline `(Dm8a, yDm8)`) render as one shrunken row while every
    neighbouring label keeps two. Which rendered pages still carry that
    fitter, and can it be replaced without touching anything else?

Rule
    Display-only repair: the injected script is replaced with the current
    `86.label_fit_script()`, which keeps `text-wrap: 'wrap'` (the template
    value) and lets each affected label follow the global font size; the
    per-node font-size cap was removed by `181`.
    Embedded elements (ids, labels, positions, edges) and each page's
    `LAYOUT_STORAGE_KEY` are gate-checked unchanged, so saved layouts and
    local edits still load.

Inputs
    Every `data/**/*.html` page whose injected fitter still carries
    `text-wrap':'none','font-size':size+'px'`.

Outputs
    The same pages with only that injected script replaced, and
    `records/<date>_type_mapper-honor-node-label-newlines/`.
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()
import importlib.util  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "m86", Path(__file__).with_name("86_merged_conserved_network.py"))
m86 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m86)

STALE_MARKER = "text-wrap':'none','font-size':size+'px'"
OLD_RE = re.compile(
    r"<script>\(function\(\)\{function info\(n\)\{var v=n\.data\('dataset_info'\);"
    r".*?'text-wrap':'none','font-size':size\+'px'.*?</script>",
    re.S)
ELEMENTS_RE = re.compile(
    r"const elements = \{\s*nodes:\s*(\[.*?\])\s*,\s*edges:\s*(\[.*?\])\s*\};",
    re.S)
LAYOUT_RE = re.compile(r"LAYOUT_STORAGE_KEY = '([^']+)'")


def log(*a):
    print(*a, flush=True)


def fail(msg):
    raise SystemExit(msg)


def elements(html):
    m = ELEMENTS_RE.search(html)
    if not m:
        fail("embedded elements JSON not found")
    return json.loads(m.group(1)), json.loads(m.group(2))


def patch_page(page):
    html = page.read_text(encoding="utf-8")
    matches = OLD_RE.findall(html)
    if len(matches) != 1:
        fail(f"{page}: expected one stale fitter, found {len(matches)}")
    old = matches[0]
    new = m86.label_fit_script()
    if old == new:
        fail(f"{page}: stale marker matched the current snippet")
    patched = html.replace(old, new, 1)
    if STALE_MARKER in patched:
        fail(f"{page}: stale marker survives the replacement")
    if patched.count(new) != 1:
        fail(f"{page}: new snippet not present exactly once")
    if elements(html) != elements(patched):
        fail(f"{page}: embedded elements changed")
    keys = [LAYOUT_RE.search(text) for text in (html, patched)]
    if not all(keys) or keys[0].group(1) != keys[1].group(1):
        fail(f"{page}: LAYOUT_STORAGE_KEY changed")
    tmp = page.with_suffix(".label-fit.tmp")
    tmp.write_text(patched, encoding="utf-8")
    try:
        tmp.replace(page)
    finally:
        if tmp.exists():
            tmp.unlink()
    return page


def main():
    log(f"[180] honor node-label newlines — {datetime.now():%Y-%m-%d %H:%M:%S}")
    pages = []
    for path in sorted(be.PROJECT.glob("data/**/*.html")):
        try:
            with path.open("rb") as fh:
                if STALE_MARKER.encode() not in fh.read():
                    continue
        except OSError:
            continue
        pages.append(path)
    if not pages:
        log("[180] no page carries the stale fitter; nothing to do")
        return
    for page in pages:
        patch_page(page)
        log(f"[180] repaired {page.relative_to(be.PROJECT)}")
    record = be.new_record("type_mapper-honor-node-label-newlines")
    be.write_provenance(record)
    rel = [str(p.relative_to(be.PROJECT)) for p in pages]
    groups = {}
    for p in rel:
        top = p.split("/")[2]
        groups[top] = groups.get(top, 0) + 1
    manifest = {
        "script": "analysis/180_honor_node_label_newlines.py",
        "operation": "replace the collided-label fitter's text-wrap none with wrap",
        "drocat_head": be.provenance()["drocat_sha"],
        "drocat_dirty": be.provenance()["drocat_dirty"],
        "pages": len(rel),
        "by_folder": groups,
        "detail": rel,
    }
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    (record / "record.md").write_text(f"""# 180 — honor node-label newlines  ({datetime.now():%Y-%m-%d})

**Question.** The collided-label fitter injected by `86` pinned
`text-wrap: 'none'`, so Dm8a/Dm8b lost the intentional
`name` newline `(synonyms)` row split and rendered as one shrunken row.

**Rule.** Display-only repair: replace that injected script with the current
`86.label_fit_script()`, which keeps `text-wrap: 'wrap'` and shrinks the font
only when a row exceeds `text-max-width`, so the parenthetical still stays on
one row. No rerender: ids, labels, positions, edges and each page's
`LAYOUT_STORAGE_KEY` are gate-checked unchanged.

**Result.** **{len(rel)}** pages repaired ({', '.join(f'{k} {v}' for k, v in sorted(groups.items()))}).
The two photo-to-clock pages include the cited
`photo-to-clock/3pct/figures/photo-to-clock_5pct_shared.html`.

**Provenance.** DROCAT `{be.provenance()['drocat_sha']}`,
dirty={be.provenance()['drocat_dirty']}; script
`analysis/180_honor_node_label_newlines.py`.
""", encoding="utf-8")
    log(f"[180] {len(rel)} pages repaired; record: {record}")


if __name__ == "__main__":
    main()

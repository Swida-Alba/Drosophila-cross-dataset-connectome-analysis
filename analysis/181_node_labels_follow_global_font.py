#!/usr/bin/env python
"""181 — keep collided node labels at the global font size.

Question
    The fitter injected by `86` capped a collided label's font size at
    `global_size * text_max_width / widest_row` (~12.6/12.3 px at a 24 px
    global size) to keep the parenthetical inside the default 80 px wrap
    width. The label must follow the global Font Size control instead.

Rule
    Display-only repair: replace the injected script with the current
    `86.label_fit_script()`, which measures the label's widest row at the
    node's current (global) font size and widens that node's
    `text-max-width` to it. No per-node `font-size` is written.
    Embedded elements (ids, labels, positions, edges) and each page's
    `LAYOUT_STORAGE_KEY` are gate-checked unchanged.

Inputs
    Every `data/**/*.html` page whose injected fitter still carries the
    per-node `font-size` assignment.

Outputs
    The same pages with only that injected script replaced, and
    `records/<date>_type_mapper-node-labels-follow-global-font/`.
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

STALE_MARKER = "'font-size':size+'px'"
OLD_RE = re.compile(
    r"<script>\(function\(\)\{function info\(n\)\{var v=n\.data\('dataset_info'\);"
    r".*?'font-size':size\+'px'.*?</script>",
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
        fail(f"{page}: expected one font-capping fitter, found {len(matches)}")
    old = matches[0]
    new = m86.label_fit_script()
    if old == new:
        fail(f"{page}: stale marker matched the current snippet")
    if "'font-size':" in new:
        fail("current fitter still assigns a per-node font-size")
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
    tmp = page.with_suffix(".font-size.tmp")
    tmp.write_text(patched, encoding="utf-8")
    try:
        tmp.replace(page)
    finally:
        if tmp.exists():
            tmp.unlink()
    return page


def main():
    log(f"[181] labels follow the global font — {datetime.now():%Y-%m-%d %H:%M:%S}")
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
        log("[181] no page carries the font-capping fitter; nothing to do")
        return
    for page in pages:
        patch_page(page)
        log(f"[181] repaired {page.relative_to(be.PROJECT)}")
    record = be.new_record("type_mapper-node-labels-follow-global-font")
    be.write_provenance(record)
    rel = [str(p.relative_to(be.PROJECT)) for p in pages]
    groups = {}
    for p in rel:
        top = p.split("/")[2]
        groups[top] = groups.get(top, 0) + 1
    manifest = {
        "script": "analysis/181_node_labels_follow_global_font.py",
        "operation": "remove the per-node font-size cap; widen text-max-width instead",
        "drocat_head": be.provenance()["drocat_sha"],
        "drocat_dirty": be.provenance()["drocat_dirty"],
        "pages": len(rel),
        "by_folder": groups,
        "detail": rel,
    }
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    (record / "record.md").write_text(f"""# 181 — collided labels follow the global font size  ({datetime.now():%Y-%m-%d})

**Question.** The `86` fitter capped a collided label's font size
(`global_size * text_max_width / widest_row`, ~12.6/12.3 px at a 24 px
global size) to keep the parenthetical inside the default 80 px wrap width.
The label must follow the global Font Size control.

**Rule.** Display-only repair: replace the injected script with the current
`86.label_fit_script()`. It measures each affected label's widest row at the
node's current (global) font size and sets that node's `text-max-width` to
the row width; it writes no `font-size`. `text-wrap:'wrap'` is kept for the
label's own newline. No rerender: ids, labels, positions, edges and each
page's `LAYOUT_STORAGE_KEY` are gate-checked unchanged.

**Result.** **{len(rel)}** pages repaired
({', '.join(f'{k} {v}' for k, v in sorted(groups.items()))}).
The photo-to-clock pages include the cited
`photo-to-clock/3pct/figures/photo-to-clock_5pct_shared.html`; Dm8a/Dm8b now
follow the global size (12 px at default, 24 px at a 24 px setting) and the
parenthetical stays on its own row.

**Provenance.** DROCAT `{be.provenance()['drocat_sha']}`,
dirty={be.provenance()['drocat_dirty']}; script
`analysis/181_node_labels_follow_global_font.py`.
""", encoding="utf-8")
    log(f"[181] {len(rel)} pages repaired; record: {record}")


if __name__ == "__main__":
    main()

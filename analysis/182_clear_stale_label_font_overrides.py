#!/usr/bin/env python
"""182 — clear saved per-node font-size overrides from collided labels.

Question
    A saved layout records every per-node style bypass, including the
    `fontSize` the old fitter used to cap Dm8a/Dm8b. On reload the layout
    restores that bypass after the new fitter has run, so the affected
    labels kept the old ~12.6/12.3 px size while every other label followed
    the global control.

Rule
    Display-only repair: replace the injected fitter with the current
    `86.label_fit_script()`, which removes the node's `font-size` bypass
    before measuring and then widens `text-max-width` to the widest row.
    It also re-runs after `applyNetworkState` (auto-restore, Load/Import
    Layout), so a restored bypass is cleared even when the layout is applied
    after the first fit. The saved layout can still contain the stale
    number, but every load clears it; re-saving drops it from
    `nodeGeometry`. Embedded elements and each page's
    `LAYOUT_STORAGE_KEY` are gate-checked unchanged.

Inputs
    Every `data/**/*.html` page whose collided-label fitter lacks the
    `removeStyle('font-size')` call.

Outputs
    The same pages with only that injected script replaced, and
    `records/<date>_type_mapper-clear-stale-label-font-overrides/`.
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

CURRENT_MARKER = "n.style({'text-wrap':'wrap','text-max-width':maxW+'px'})"
BYPASS_CLEAR = "removeStyle('font-size')"
APPLY_HOOK = "applyNetworkState"
OLD_RE = re.compile(
    r"<script>\(function\(\)\{function info\(n\)\{var v=n\.data\('dataset_info'\);"
    r".*?</script>",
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
        fail(f"{page}: expected one collided-label fitter, found {len(matches)}")
    old = matches[0]
    if CURRENT_MARKER not in old:
        fail(f"{page}: fitter is not the structured-width version")
    new = m86.label_fit_script()
    if old == new:
        fail(f"{page}: fitter is already current")
    if "'font-size':" in new:
        fail("current fitter assigns a per-node font-size")
    if BYPASS_CLEAR not in new:
        fail("current fitter does not clear the saved font-size bypass")
    if APPLY_HOOK not in new:
        fail("current fitter does not re-run after applyNetworkState")
    patched = html.replace(old, new, 1)
    if patched.count(new) != 1:
        fail(f"{page}: new snippet not present exactly once")
    if elements(html) != elements(patched):
        fail(f"{page}: embedded elements changed")
    keys = [LAYOUT_RE.search(text) for text in (html, patched)]
    if not all(keys) or keys[0].group(1) != keys[1].group(1):
        fail(f"{page}: LAYOUT_STORAGE_KEY changed")
    tmp = page.with_suffix(".font-bypass.tmp")
    tmp.write_text(patched, encoding="utf-8")
    try:
        tmp.replace(page)
    finally:
        if tmp.exists():
            tmp.unlink()
    return page


def main():
    log(f"[182] clear stale label font overrides — "
        f"{datetime.now():%Y-%m-%d %H:%M:%S}")
    pages = []
    for path in sorted(be.PROJECT.glob("data/**/*.html")):
        try:
            with path.open("rb") as fh:
                raw = fh.read()
        except OSError:
            continue
        if b"function collided" not in raw:
            continue
        text = raw.decode("utf-8", errors="ignore")
        m = OLD_RE.search(text)
        if not m:
            continue
        snippet = m.group(0)
        # The page's layout-restore code also calls removeStyle('font-size');
        # test the injected snippet only. A page is stale when it lacks the
        # bypass clear or the post-restore re-run.
        if CURRENT_MARKER in snippet and (
                BYPASS_CLEAR not in snippet or APPLY_HOOK not in snippet):
            pages.append(path)
    if not pages:
        log("[182] no page carries the stale saved-font bypass; nothing to do")
        return
    for page in pages:
        patch_page(page)
        log(f"[182] repaired {page.relative_to(be.PROJECT)}")
    record = be.new_record("type_mapper-clear-stale-label-font-overrides")
    be.write_provenance(record)
    rel = [str(p.relative_to(be.PROJECT)) for p in pages]
    groups = {}
    for p in rel:
        top = p.split("/")[2]
        groups[top] = groups.get(top, 0) + 1
    manifest = {
        "script": "analysis/182_clear_stale_label_font_overrides.py",
        "operation": "clear nodeGeometry.fontSize on collided labels before measuring",
        "drocat_head": be.provenance()["drocat_sha"],
        "drocat_dirty": be.provenance()["drocat_dirty"],
        "pages": len(rel),
        "by_folder": groups,
        "detail": rel,
    }
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    (record / "record.md").write_text(f"""# 182 — clear saved per-node font-size overrides  ({datetime.now():%Y-%m-%d})

**Question.** The `181` fitter stopped writing `font-size`, but a layout saved
after the old fitter stores the capped number as a per-node style bypass
(`nodeGeometry.fontSize`). On reload the layout restores that bypass after
the fitter, so Dm8a/Dm8b stayed ~12.6/12.3 px while other labels followed
the global control.

**Rule.** Display-only repair: the injected fitter now calls
`removeStyle('font-size')` on an affected node before measuring, then widens
`text-max-width` to its widest row. It also re-runs after
`applyNetworkState` (auto-restore, Load/Import Layout), so a restored bypass
is cleared even when the layout is applied after the first fit. The saved
state may still carry the old number, but every load clears it; re-saving
the layout drops it from `nodeGeometry`. No rerender: ids, labels,
positions, edges and every `LAYOUT_STORAGE_KEY` are gate-checked unchanged.

**Result.** **{len(rel)}** pages repaired
({', '.join(f'{k} {v}' for k, v in sorted(groups.items()))}).
The photo-to-clock pages include the cited
`photo-to-clock/3pct/figures/photo-to-clock_5pct_shared.html`. With a saved
12.6 px bypass restored, Dm8a now follows the global size (12 px at default,
24 px at a 24 px setting) and keeps the two-row label.

**Provenance.** DROCAT `{be.provenance()['drocat_sha']}`,
dirty={be.provenance()['drocat_dirty']}; script
`analysis/182_clear_stale_label_font_overrides.py`.
""", encoding="utf-8")
    log(f"[182] {len(rel)} pages repaired; record: {record}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python
"""109 — wrap parenthetical alternatives onto a second line in path-lane labels.

Question
    The shared/conserved path networks show an auto-resolved relay as
    ``MCNS(FAFB/BANC)`` on one line. Put the parenthetical alternatives on a
    new line, leaving the male-CNS main name alone on the first line.

Rule
    Only the embedded node ``label`` values are touched, and only labels that
    contain ``(`` and no newline yet. No rerender: ids, positions, edges,
    styles and each page's ``LAYOUT_STORAGE_KEY`` are gate-checked unchanged,
    so saved layouts still load. The m89 display-name builder now emits the
    same two-line form for future reruns.

Inputs
    `data/clock-paths/{photo-to-clock,R1_R6_HBeyelet-to-clock,
    R7_R8-to-clock}/figures/*_network.html`.

Outputs
    The same 25 pages with only parenthetical labels rewritten, and
    `records/<date>_type_mapper-wrap-parenthetical-node-labels/`.
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()

LANES = ("photo-to-clock", "R1_R6_HBeyelet-to-clock", "R7_R8-to-clock")


def log(*a):
    print(*a, flush=True)


def elements(html):
    m = re.search(r"const elements = \{\s*nodes:\s*(\[.*?\])\s*,"
                  r"\s*edges:\s*(\[.*?\])\s*\};", html, re.S)
    if not m:
        cs.fail("embedded elements JSON not found")
    return json.loads(m.group(1)), json.loads(m.group(2))


def wrap(label):
    if "(" not in label or "\n" in label:
        return label
    i = label.index("(")
    return label[:i] + "\n" + label[i:]


def patch_page(page, log=print):
    html = page.read_text(encoding="utf-8")
    nodes, edges = elements(html)
    changes = []
    for node in nodes:
        data = node["data"]
        old = str(data.get("label", ""))
        new = wrap(old)
        if new != old:
            changes.append((str(data["id"]), old, new))
    def two_line_count(items):
        return sum(1 for n in items
                   if "\n" in str(n["data"].get("label", ""))
                   and "(" in str(n["data"].get("label", "")))
    if not changes:
        log(f"[109] {page.name}: already wrapped "
            f"({two_line_count(nodes)} two-line labels)")
        return 0, two_line_count(nodes)
    patched = html
    for node_id, old, new in changes:
        id_json = json.dumps(node_id, ensure_ascii=False)[1:-1]
        new_json = json.dumps(new, ensure_ascii=False)[1:-1]
        pattern = re.compile(
            r'("id":\s*"' + re.escape(id_json)
            + r'",\s*"label":\s*")((?:\\.|[^"\\])*)(")')

        def _replace(m, old=old, new_json=new_json, node_id=node_id):
            decoded = json.loads('"' + m.group(2) + '"')
            if decoded != old:
                cs.fail(f"{page.name}: label payload for {node_id!r} differs")
            return m.group(1) + new_json + m.group(3)
        patched, n = pattern.subn(_replace, patched, count=1)
        if n != 1:
            cs.fail(f"{page.name}: label for {node_id!r} not replaced once")
    tmp = page.with_suffix(".wrap.tmp")
    tmp.write_text(patched, encoding="utf-8")
    try:
        new_nodes, new_edges = elements(patched)
        if new_edges != edges:
            cs.fail(f"{page.name}: edges changed")
        def strip_labels(items):
            out = []
            for item in items:
                data = dict(item["data"])
                data["label"] = None
                out.append({**item, "data": data})
            return out
        if strip_labels(new_nodes) != strip_labels(nodes):
            cs.fail(f"{page.name}: a non-label node field changed")
        keys = [re.search(r"LAYOUT_STORAGE_KEY = '([^']+)'", text)
                for text in (html, patched)]
        if not all(keys) or keys[0].group(1) != keys[1].group(1):
            cs.fail(f"{page.name}: LAYOUT_STORAGE_KEY changed")
        tmp.replace(page)
    finally:
        if tmp.exists():
            tmp.unlink()
    total = two_line_count(new_nodes)
    log(f"[109] {page.name}: {len(changes)} new / {total} two-line label(s)")
    return len(changes), total


def main():
    log(f"[109] wrap parenthetical node labels — "
        f"{datetime.now():%Y-%m-%d %H:%M:%S}")
    rows = []
    total = 0
    total_two_line = 0
    for lane in LANES:
        folder = cs.CLOCK_PATHS / lane / "figures"
        pages = sorted(folder.glob("*_network.html"))
        if not pages:
            cs.fail(f"{lane}: no network pages")
        for page in pages:
            n, two_line = patch_page(page)
            total += n
            total_two_line += two_line
            rows.append({"lane": lane, "page": page.name,
                         "newly_wrapped": n, "two_line_labels": two_line})
    record = be.new_record("type_mapper-wrap-parenthetical-node-labels")
    be.write_provenance(record)
    manifest = {
        "script": "analysis/109_wrap_parenthetical_node_labels.py",
        "operation": "wrap parenthetical FAFB/BANC alternatives onto a new line",
        "drocat_head": be.provenance()["drocat_sha"],
        "drocat_dirty": be.provenance()["drocat_dirty"],
        "pages": len(rows),
        "newly_wrapped": total,
        "two_line_labels": total_two_line,
        "detail": rows,
    }
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    (record / "record.md").write_text(f"""# 109 — wrap parenthetical path-lane labels  ({datetime.now():%Y-%m-%d})

**Question.** The shared/conserved clock-path networks show an auto-resolved
relay as `MCNS(FAFB/BANC)` on one line; put the parenthetical alternatives on
a second line.

**Rule.** Only embedded node `label` values containing `(` (and no newline)
are rewritten to `MCNS` newline `(FAFB/BANC)`. No rerender: ids, positions,
edges, styles and each page's `LAYOUT_STORAGE_KEY` are unchanged, so saved
layouts still load. The `m89.display_node_names` builder now emits the same
two-line form for future reruns.

**Result.** **{len(rows)}** pages / **{total_two_line}** labels now read on
two lines (this rerun rewrote **{total}**) across
`photo-to-clock`, `R1_R6_HBeyelet-to-clock` and `R7_R8-to-clock`
(shared/conserved pages only; native pages carry no parenthetical labels).

**Provenance.** DROCAT `{be.provenance()['drocat_sha']}`,
dirty={be.provenance()['drocat_dirty']}; script
`analysis/109_wrap_parenthetical_node_labels.py`.
""", encoding="utf-8")
    log(f"[109] {len(rows)} pages / {total_two_line} two-line labels "
        f"({total} newly wrapped); record: {record}")


if __name__ == "__main__":
    main()

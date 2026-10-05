# Issue: SVG export splits multi-line node labels into separate text boxes

**Repo:** DROCAT (`vispath-subproject` + `src/comparison/mapping_visualization.py`)
**Reported by:** the `_clock_production` article session (2026-10-05)
**Triggered by:** the tier-ladder flowcharts in
`_clock_production/data/clock_native_and_mapper/*_tiers.html`, whose node labels intentionally
contain a `\n` (name line + count line) since 2026-10-04.

## Symptom

Exporting a network view as SVG (Import & Export → SVG) and importing it into PowerPoint or
Adobe Illustrator yields **one text box per label LINE** instead of one text box per label.
A node whose on-screen label reads

```
BANC mapped
207
```

arrives as two independent, un-grouped text boxes (`BANC mapped` and `207`) that must be
moved/edited separately; the same applies to every wrapped label.

## Reproduction

1. Open any vispath mapping/network view with a multi-line node label (a label containing
   `\n`, or any label long enough to wrap — cytoscape wraps automatically).
2. Export as SVG.
3. Inspect the file: each label line is its own `<text>` element. Measured on the
   tier-ladder figure (15 nodes, every label two-line): the export contains **33 `<text>`
   elements for 15 labels** — sample:

```xml
<text …>"circadian_neuron" </text>      <!-- line 1 of one label -->
<text …>162</text>                       <!-- line 2 of the SAME label, sibling element -->
```

## Root cause (chain)

1. **Cytoscape's canvas renderer draws a multi-line label as one `fillText()` call per
   line** (it splits the wrapped label into lines and offsets each by the line height).
2. The SVG export is produced by the **`cytoscape-svg@0.4.0`** extension
   (loaded from CDN in `vispath-subproject/src/vispath_pkg/vispath.py:68-69`), which proxies
   the canvas context. Its text implementation
   (`__applyText`, in the fetched `cytoscape-svg.js@0.4.0`) creates **a brand-new `<text>`
   element per `fillText()` call and appends it as a sibling** — and the file contains
   **no `<tspan>` handling at all** (zero occurrences). There is also no per-label grouping
   that an importer could use to re-associate the lines.
3. The in-repo post-pass **`sanitizeSvgForOffice`**
   (`vispath-subproject/src/vispath_pkg/shared_controls.py:286`, called from
   `exportCytoscapeToImage` at `shared_controls.py:564`) repairs paths, colors, groups and
   edges for Office import but **has no text/tspan handling** — so the per-line `<text>`
   elements survive into the exported file, and Office converters obligingly make one text
   box each.

So the defect is not in how labels are styled; it is that **the export pipeline never
re-merges the per-line `<text>` elements that cytoscape's per-line `fillText` naturally
produces through cytoscape-svg's one-`<text>`-per-call serializer.**

## Expected behavior

One `<text>` element per node label, with one `<tspan x=… y=…>` child per line:

```xml
<text font-family="…" font-size="12" text-anchor="middle">
  <tspan x="497.3" y="352.0">BANC mapped</tspan>
  <tspan x="497.3" y="368.0">207</tspan>
</text>
```

PowerPoint and Illustrator import that as **one text box with two lines**, editable and
movable as a unit.

## Suggested fix (option A — recommended, in-repo)

Add a `mergeMultilineLabels(root)` pass to `sanitizeSvgForOffice` (it already walks the DOM
for paths/groups, so this matches the architecture; no dependency change):

- Group **sibling `<text>` elements** that share identical `font-family`, `font-size`,
  `font-weight`, `text-anchor` (and near-identical `x` for centered labels) and whose `y`
  values differ by ≈ one line height (the previous element's font-size is the yardstick).
- Merge each group into a single `<text>` (first element's attributes and first-line `x`)
  whose children are `<tspan x=… y=…>line</tspan>` in reading order; drop the absorbed
  elements.
- Order matters: run it before the empty-group cleanup, and leave single-line `<text>`
  elements untouched.

Verification: export the tier-ladder figure; the SVG must contain exactly one `<text>` per
labeled node (15 labels → 15 `<text>` elements, each with 2 `<tspan>` children), and the
file must open in PowerPoint as one text box per label.

## Alternative (option B — heavier, fixes every consumer)

Vendor `cytoscape-svg` into `vispath-subproject` (it is currently a CDN script tag) and patch
its `__applyText` to buffer consecutive same-style text calls and emit `<tspan>`s. Cleaner
at the source, but a vendoring + upstream-behavior change; option A is localized and
sufficient.

## Notes

- Do **not** fix this by wrapping the `<text>` elements in a `<g>`: PowerPoint still creates
  one text box per `<text>` element; grouping does not merge text boxes.
- The bug predates the tier-ladder figures — **any** wrapped label in **any** vispath SVG
  export is affected; the tier-ladder figures simply guarantee it on every node via
  intentional `\n` labels.

# DROCAT workflow visualization

Date: 2026-11-09.

Updated the author edge list and rendered a conceptual network using the DROCAT vispath backend. No connectome data or measurements.

Script: `analysis/240_drocat_workflow_viz.py`. Outputs: `data/DROCAT-workflow-viz/`.

{
  "date": "2026-11-09",
  "kind": "radial editorial capability diagram",
  "nodes": 52,
  "edges": 51,
  "layout": "Author radial structure refined on harmonic local rows and columns",
  "source_sha256": "b68c8d1c665ebe576a933d538b3920bb671e8520592c05aac281fb24bd279df7",
  "renderer": "vispath_pkg.VisualizePath._plot_cytoscape_network",
  "script": "analysis/240_drocat_workflow_viz.py",
  "user_changes": [
    "Interfaces node between DROCAT and Web UI, with CLI/skills siblings",
    "Radial module hubs; sibling leaves aligned in local rows or columns",
    "Smooth module-to-detail tint, size and border progression",
    "Five flat inputs directly to DROCAT",
    "No waypoints; straight connectors",
    "Core/module/detail styles; highlight DROCAT and Web UI",
    "Flatten connection analysis; omit reviewed groups and morphology qualification",
    "Remove Find Lines to FlyLight cross-link; use border ports for straight branch fans",
    "Web UI centred; remove shared-backend and customization nodes",
    "Remove search scope and budgets",
    "Remove fixed/adaptive threshold policy",
    "Keep shortest, strongest and complete together",
    "Separate bodyId-level and type-level search",
    "Centre incoming arrows on flat faces; keep ports clear of rounded corners",
    "FlyLight has Download / summaries as its sole detail node",
    "Native snapped anchors use visible padded outer rim, including border radius",
    "Five module roots use darker group colours and white text"
  ],
  "outputs": "data/DROCAT-workflow-viz"
}


2026-11-10 single line spacing: regenerated from DROCAT c8374433; all 69 text paragraphs use native 100% line spacing. Authored layout and portable saving verified. Prior generation: `archive/2026-11-10_workflow-before-single-spacing-160813/`.

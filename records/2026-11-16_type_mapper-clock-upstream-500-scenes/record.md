# 259 — 12-type 500-synapse scenes (2026-11-16)

**Question.** Render the 12 upstream types above 500 FM-mean
synapses for the deck's new pages.

**Result.** FAFB: 12 types, 56 cells, VNC=False, brain-only=False; MCNS: 12 types, 52 cells, VNC=True, brain-only=True; BANC: 10 types, 24 cells, VNC=True, brain-only=True.

One type scene per volume (12 layers, coverage-rank order) so the
profiles share a camera; MCNS/BANC also render a brain-only scene
for the mesh pages. Front/bottom/left, 1600x900, tube skeletons.

**Provenance.** DROCAT `ba000de75ca41d3d88c401ec31edaad9ad5ba807`, dirty=False; script
`analysis/259_bilateral_500_scenes.py`. Deck: `221`.

# 2026-11-18 - pre/post sites on the PRW041/SMP582 skeletons

## Question

PRW041 and SMP582 project dorsoventrally. Where are their
presynaptic and postsynaptic sites along that projection?
MCNS and FAFB only.

## Run

- Script: `analysis/309_pre_post_dv_skeleton.py`
- DROCAT datasets: `flywire_FAFB_v783`, `male-cns_v1_0`
- Renderer: `VisualizeSkeleton`, `synapse_mode='pre_post'`,
  line skeletons, all annotated cells per type.
- FAFB sites: local raw synapse table (`pre` and `post` coordinates).
- MCNS sites: NeuPrint `male-cns:v1.0` `Synapse` nodes
  (`bodyId` owner, `type`, `location.coordinates`), fetched per
  cell with retries and cached before rendering.
- Four scenes: FAFB/MCNS x PRW041/SMP582; front and left views.

## Main results

- FAFB PRW041 (CB1230), 5 cells: pre 2,365, post 1,138; DV medians 280.8 / 289.2 um.
- FAFB SMP582 (SMP582), 2 cells: pre 1,657, post 1,213; DV medians 118.0 / 113.7 um.
- MCNS PRW041 (PRW041), 6 cells: pre 2,128, post 2,377; DV medians 256.5 / 273.8 um.
- MCNS SMP582 (SMP582), 2 cells: pre 1,520, post 2,537; DV medians 95.8 / 84.7 um.

Both types show a dorsal arbor and a ventral arbor at the
GNG end, joined by a long stalk. Pre- and post-synaptic sites are
not uniformly mixed: the DV profiles and the lateral panels show
where each class concentrates. The scenes are interactive; the
composite gives the static four-row view.

## Gates

- MCNS raw site counts match the 308 ROI totals per type and role.
- FAFB scene site counts match the 308 raw totals.
- Each scene has one HTML and two exported views.
- No BANC data.

## Next steps

If the pair needs a paper panel, use the lateral column as the
main DV view; the front column is the LR-DV control.

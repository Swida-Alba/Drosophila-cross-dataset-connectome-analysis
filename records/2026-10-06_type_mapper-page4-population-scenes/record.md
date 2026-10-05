# 2026-10-06 — `40`: page 4's nine panels as tree-legend scene HTMLs, in figures/

**Question.** Page 4's nine panels are PNG overlays with a flat layer legend. The user asked for
the inspectable versions: the same nine neuron sets, the same colours, rendered by the UI's
visualization>skeleton backend with `legend_mode='tree'` and synapses skipped, saved in `figures/`.

**Script.** `python analysis/40_page4_population_scene_htmls.py`. The same `VisualizeSkeleton`
backend and the same kwargs as `21.render_overlay`'s scene pass, with exactly one difference:
`legend_mode='tree'` (the overlays used `'layer'`). Same neuron sets as the panels and as `36`'s
memberships — page 1 = `03`'s claims (204/242/198), page 2 = `21`'s plated rosters (219/242/213),
page 3 = the published validated tables (245/242/198) — same per-type palette colours,
`skip_synapse=True`, tube mode, native brain mesh at the overlays' alpha 0.2. Verified in the
manifests: `legend_mode: tree`, 21 layer names per scene.

**Outputs** — `figures/type_mapper-page4-population-scenes/` (UNTRACKED on purpose: nine
self-contained scene HTMLs, data inline + CDN libraries, ~20–44 MB each ≈ 275 MB total — an
inspection aid, not a deliverable; every sha256 is in the manifest and `git add -f` publishes any
on request):

| scene | neurons | types | size | render | sha256 |
|---|---|---|---|---|---|
| `page1_BANC` | 198 | 21 | 41.5 MB | 202.0 s | `45b08528527e…` |
| `page1_FAFB` | 242 | 21 | 21.3 MB | 142.4 s | `6a4120b8f659…` |
| `page1_MCNS` | 204 | 21 | 19.4 MB | 51.5 s | `280f53d15ba5…` |
| `page2_BANC` | 213 | 21 | 44.1 MB | 210.3 s | `0eb7624b69b5…` |
| `page2_FAFB` | 242 | 21 | 21.3 MB | 137.8 s | `8cebc2dfd538…` |
| `page2_MCNS` | 219 | 21 | 20.1 MB | 46.5 s | `adba19ff334f…` |
| `page3_BANC` | 198 | 21 | 42.2 MB | 223.9 s | `63e8c267740b…` |
| `page3_FAFB` | 242 | 21 | 21.3 MB | 138.3 s | `63cd799b13cf…` |
| `page3_MCNS` | 245 | 21 | 21.3 MB | 48.2 s | `26837d300dc0…` |

**Sources, cited.** page 1 = `03`'s profile groups (`…clock_profile_groups.json`, adopted claims);
page 2 = `21`'s plated membership CSVs (`records/2026-10-04_…/{mcns219,banc213}_rows.csv`);
page 3 = the published validated tables by `settled_type` (`MCNS_validated_245.csv`,
`BANC_validated_198.csv`). FAFB is §0's 242 on every page, so the three FAFB scenes are the same
neuron set with one file each — as on page 4, where the FAFB panel image is shared by all three
rows.

**Not claimed.** An inspection aid; no count, claim or table moves.

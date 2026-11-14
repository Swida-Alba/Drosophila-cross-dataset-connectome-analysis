# 220 — upstream group scenes, brain-only profiles (2026-11-08)

**Question.** The deck's full-mesh pages should not carry the nerve
cord where no AN*/DN* cell is plotted. Which profiles do they need?

**Result.** FAFB (already brain-only, 14 profiles reused); MCNS 14 type profiles × 3 views in 95.1s; BANC 10 type profiles × 3 views in 208.6s.

**Rule.** The nerve-cord mesh is drawn only where an AN*/DN* cell is plotted: the mesh pages draw the VNC only for
the AN* and DN* upstream rows (DNpe053, AN05B101) and for a group
whose membership contains one (s-CPDN3d1 via DNpe053, Other clock
via AN05B101). Every other mesh plot uses the brain-only profiles.
The profiles come from one extra scene per VNC-bearing volume with
`vnc_mesh=False`, so a group composite never mixes two camera fits;
FAFB reuses its existing (already brain-only) profiles. The shipped
VNC scene and `type_profiles` are untouched — the skeleton pages
still use them.

**Outputs.** `scenes/profiles_<VOL>.json` gains
`type_profiles_brain` and `type_profiles_brain_meta`;
`scenes/groups_manifest.json` records the rule. Work renders under
`data/processed/clock-upstream-group-scenes-brain-20261108_230248/` (ignored).

**Provenance.** DROCAT `84b5d0b2fc8f769cb9b37665cd4c5c26678c481c`, dirty=False; script
`analysis/220_upstream_group_scenes.py`. Deck: `221`.

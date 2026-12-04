"""UI audit 2026-11-27, UI-006: per-tab gating matrices.

The audit found gating expressed in three idioms (``enable_only_when`` in
the NeuronBridge tabs, hand-rolled ``_sync*`` handlers everywhere else,
inline lambdas) and tested only where a round happened to add a test. The
33 ``_sync*`` handlers are mostly value-containment logic that has no
``enable_only_when`` equivalent (multi-way mode switches, option-list
pruning, exclusivity enforcement), so wholesale migration would *change
behaviour*, not unify it. What was actually missing is the tests: each
hand-rolled gate now has a cycle pinning its enabled/visible set.

The relationships pinned here are the untested ones — morphology's
custom-group gate and the NB ``enable_only_when`` sites were already
covered (``test_custom_group_mode_disables_the_ignored_query_input``,
``test_neuronbridge_parameters.py``), so they are not repeated.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pytest  # noqa: E402
from nicegui import Client  # noqa: E402
from nicegui.page import page  # noqa: E402


def _by_label(client, label):
    """The single control whose label prop or checkbox caption is *label*."""
    found = [
        element for element in client.elements.values()
        if (getattr(element, "_props", {}) or {}).get("label") == label
        or getattr(element, "text", None) == label
    ]
    assert len(found) == 1, f"{label}: found {len(found)} candidates"
    return found[0]


def _mount(factory, url):
    client = Client(page(url))
    with client:
        factory()
    return client


# ---------------------------------------------------------------------------
# find_shortest: _sync_coverage_custom — the Custom % field follows the
# two coverage selects (either side is enough; both switching away hides it).
# ---------------------------------------------------------------------------
def test_find_shortest_custom_coverage_pct_follows_the_coverage_selects():
    from ui.tabs.find_shortest import create_find_shortest_tab

    client = _mount(create_find_shortest_tab, "/fs-coverage-gate")
    custom = _by_label(client, "Custom Coverage %")
    source = _by_label(client, "Source Coverage")
    target = _by_label(client, "Target Coverage")

    # Default Any/Full: the custom percentage is meaningless, so it hides.
    assert custom.visible is False

    source.set_value("Custom %")
    assert custom.visible is True

    source.set_value("Any")
    assert custom.visible is False

    target.set_value("Custom %")
    assert custom.visible is True

    # Both sides custom: still exactly one field, driven by either select.
    source.set_value("Custom %")
    assert custom.visible is True

    target.set_value("Full")
    assert custom.visible is True
    source.set_value("Any")
    assert custom.visible is False


# ---------------------------------------------------------------------------
# inter_dataset: _sync_xcoverage — the coverage early-stop is a
# shortest-path-only feature; 'all' mode must disable all three controls.
# (path_mode changes route through _apply_path_mode_defaults, which calls
# _sync_xcoverage; the selects' own changes route through the direct wiring.)
# ---------------------------------------------------------------------------
def test_inter_dataset_coverage_controls_follow_the_path_enumeration_mode():
    from ui.tabs.inter_dataset import create_inter_dataset_tab

    client = _mount(create_inter_dataset_tab, "/id-xcoverage-gate")
    path_mode = _by_label(client, "Path Enumeration")
    source = _by_label(client, "Source Coverage (shortest)")
    target = _by_label(client, "Target Coverage (shortest)")
    custom = _by_label(client, "Custom Coverage % (shortest)")

    # Default 'all': every path within the layer limit — the coverage
    # early-stop cannot apply, so all three controls are off.
    assert source.enabled is False
    assert target.enabled is False
    assert custom.visible is False

    path_mode.set_value("shortest")
    assert source.enabled is True
    assert target.enabled is True
    # Enabled but not custom: the percentage stays hidden.
    assert custom.visible is False

    target.set_value("Custom %")
    assert custom.visible is True

    target.set_value("Full")
    assert custom.visible is False

    # Back to 'all': the selects lock again and a custom value stops
    # mattering even mid-edit.
    target.set_value("Custom %")
    path_mode.set_value("all")
    assert source.enabled is False
    assert target.enabled is False
    assert custom.visible is False


# ---------------------------------------------------------------------------
# type_validation: _sync_stage_visibility — every stage knob follows the
# switch that makes its stage run; nothing else may toggle them.
# ---------------------------------------------------------------------------
@pytest.fixture
def tmvev_stage_controls():
    from ui.tabs import create_type_validation_tab

    client = _mount(create_type_validation_tab, "/tmvev-stage-gates")
    return {
        "morph": _by_label(client, "Morphology verification"),
        "morph_floor": _by_label(client, "Morph AUC floor"),
        "visualize": _by_label(client, "Render 3D review scenes"),
        "max_scenes": _by_label(client, "Max scenes (0 = every parent)"),
        "backward": _by_label(
            client, "Backward (reciprocal) homolog evidence"),
        "backward_top_n": _by_label(client, "Backward top N"),
        "backward_max": _by_label(client, "Backward max neurons"),
        "backward_cap": _by_label(client, "Backward per-branch cap"),
        "backward_pool": _by_label(client,
                                    "Backward scans unmatched pool members"),
    }


def test_tmvev_stage_knobs_follow_their_stage_switches(tmvev_stage_controls):
    controls = tmvev_stage_controls

    # Defaults on: knobs visible, no gate surprises at mount time.
    assert controls["morph_floor"].visible is True
    assert controls["max_scenes"].visible is True
    for key in ("backward_top_n", "backward_max", "backward_cap",
                "backward_pool"):
        assert controls[key].visible is True, key

    # Morphology stage off: its floor hides, everything else untouched.
    controls["morph"].set_value(False)
    assert controls["morph_floor"].visible is False
    assert controls["max_scenes"].visible is True
    controls["morph"].set_value(True)
    assert controls["morph_floor"].visible is True

    # Scenes off: the cap hides (and the styling panel — pinned in
    # test_type_validation_tab already — follows the same switch).
    controls["visualize"].set_value(False)
    assert controls["max_scenes"].visible is False
    assert controls["morph_floor"].visible is True
    controls["visualize"].set_value(True)
    assert controls["max_scenes"].visible is True

    # Backward evidence off: all four backward knobs hide at once.
    controls["backward"].set_value(False)
    for key in ("backward_top_n", "backward_max", "backward_cap",
                "backward_pool"):
        assert controls[key].visible is False, key
    assert controls["max_scenes"].visible is True
    controls["backward"].set_value(True)
    for key in ("backward_top_n", "backward_max", "backward_cap",
                "backward_pool"):
        assert controls[key].visible is True, key


# ---------------------------------------------------------------------------
# visualization (skeleton): _sync_simplification_controls — line renders
# have no mesh to decimate, so the whole simplification cluster disables;
# tube renders keep the method, and the mesh % unlocks only when the
# method default is unchecked.
# ---------------------------------------------------------------------------
def test_skeleton_simplification_cluster_follows_the_skeleton_mode():
    from ui.tabs.visualization import create_visualization_tab

    client = _mount(create_visualization_tab, "/skeleton-simplification-gate")
    mode = _by_label(client, "Skeleton Mode")
    default = _by_label(client, "Use Default Mesh Simplification")
    method = _by_label(client, "Simplification Method")
    mesh = _by_label(client, "Mesh Simplification (faces removed)")

    # Default tube render: the cluster is live; the mesh % is driven by
    # the default-simplification switch, so it starts disabled.
    assert default.enabled is True
    assert method.enabled is True
    assert mesh.enabled is False

    # Line renders bypass the mesh entirely: the whole cluster disables.
    mode.set_value("line")
    assert default.enabled is False
    assert method.enabled is False
    assert mesh.enabled is False

    mode.set_value("tube")
    assert default.enabled is True
    assert method.enabled is True

    # Unchecking the method default is what unlocks the mesh %.
    default.set_value(False)
    assert mesh.enabled is True
    default.set_value(True)
    assert mesh.enabled is False

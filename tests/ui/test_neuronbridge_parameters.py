"""UI regression tests for shared NeuronBridge controls."""

import sys
from pathlib import Path

import pytest
from nicegui import Client
from nicegui.page import page

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from ui.config import DEFAULTS  # noqa: E402
from ui.tabs.nb_colabel import create_nb_colabel_tab  # noqa: E402
from ui.tabs.nb_find_neuron import create_nb_find_neuron_tab  # noqa: E402


@pytest.mark.parametrize(
    ("factory", "url"),
    [
        (create_nb_find_neuron_tab, "/nb-find-neuron-parameters"),
        (create_nb_colabel_tab, "/nb-colabel-parameters"),
    ],
)
def test_neuronbridge_tabs_share_top_n_and_score_cutoff_defaults(factory, url):
    client = Client(page(url))
    with client:
        factory()

    controls = {
        element._props.get("label"): element
        for element in client.elements.values()
        if getattr(element, "_props", {}).get("label")
    }

    assert controls["Algorithm"].value == DEFAULTS["match_algorithm"] == "cds"
    assert controls["Top N Matches Per Line"].value == DEFAULTS["nb_top_n"] == 50
    assert controls["Score Cutoff"].value == DEFAULTS["nb_min_score"] == 30000
    assert "Top N Results" not in controls
    assert "Top N Neurons Per Line" not in controls


# ---------------------------------------------------------------------------
# Profile PDF is a child of the 3D visualization (NB-UI-02 / NB-UI-06) and the
# dead per-tab 'Profile Background' control is gone (NB-UI-05).
# ---------------------------------------------------------------------------

def _controls(factory, url):
    client = Client(page(url))
    with client:
        factory()
    controls = {}
    for element in client.elements.values():
        props = getattr(element, "_props", {})
        label = props.get("label")
        if label:
            controls[label] = element
        # Checkboxes keep their caption in `.text`, not in the label prop.
        text = getattr(element, "text", None)
        if isinstance(text, str) and text:
            controls.setdefault(text, element)
    return controls


def test_profile_formats_only_when_the_parent_is_on():
    from ui.components.common import profile_formats

    assert profile_formats(True, True) == ["pdf"]
    assert profile_formats(True, False) is None
    assert profile_formats(False, True) is None


def test_find_neuron_profile_pdf_replaces_pdf_summary():
    controls = _controls(create_nb_find_neuron_tab, "/nb-find-neuron-profile")

    assert "Profile PDF" in controls
    assert "PDF Summary" not in controls
    assert "Profile Background" not in controls


def test_find_neuron_profile_controls_follow_visualize_top_neurons():
    controls = _controls(create_nb_find_neuron_tab, "/nb-find-neuron-profile-gate")
    visualize = controls["Visualize Top Neurons"]
    profile = controls["Profile PDF"]
    cols = controls["Profile Images Per Page (cols)"]
    rows = controls["Profile Images Per Page (rows)"]

    assert profile.value is True
    assert profile.enabled and cols.enabled and rows.enabled

    visualize.set_value(False)
    assert not profile.enabled
    assert not cols.enabled and not rows.enabled

    visualize.set_value(True)
    assert profile.enabled and cols.enabled and rows.enabled


def test_colabel_profile_pdf_defaults_off_and_follows_3d_skeleton():
    controls = _controls(create_nb_colabel_tab, "/nb-colabel-profile")

    assert "Profile PDF" in controls
    assert "Profile Background" not in controls

    profile = controls["Profile PDF"]
    cols = controls["Profile Images Per Page (cols)"]
    assert profile.value is False
    assert not profile.enabled and not cols.enabled

    controls["3D Skeleton"].set_value(True)
    assert profile.enabled and cols.enabled


# ---------------------------------------------------------------------------
# Every Sort By option must be a key the engine implements (NB-UI-04)
# ---------------------------------------------------------------------------

def test_sort_by_options_match_the_engine_vocabulary():
    """The dropdowns and the engine must offer/accept the same keys; the old
    `type_avg_score` option was silently replaced by `max_score` in every
    backend branch (NB-UI-04)."""
    from src.neuronbridge_params import TYPE_SORT_KEYS
    from src.neuronbridge_finder import TYPE_SORT_KEYS as ENGINE_TYPE_SORT_KEYS

    assert TYPE_SORT_KEYS == ENGINE_TYPE_SORT_KEYS

    for factory, url in (
        (create_nb_find_neuron_tab, "/nb-find-neuron-sort-keys"),
        (create_nb_colabel_tab, "/nb-colabel-sort-keys"),
    ):
        controls = _controls(factory, url)
        offered = list(controls["Sort By"].options)
        assert offered == list(TYPE_SORT_KEYS), (factory.__name__, offered)

"""UI regression tests for shared NeuronBridge controls."""

import asyncio
import sys
from pathlib import Path

import pytest
from nicegui import Client
from nicegui.page import page

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

import ui.line_history_store as lhs  # noqa: E402
from ui.components.output_panel import OutputPanel  # noqa: E402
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

def _labelled_controls(client):
    """Label (or checkbox caption) -> element, for every labelled control."""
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


def _controls(factory, url):
    client = Client(page(url))
    with client:
        factory()
    return _labelled_controls(client)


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

    # The layout inputs only shape the profile PDF: with the switch off they
    # are inert, so they follow the switch as well as the parent.
    profile.set_value(False)
    assert profile.enabled and not cols.enabled and not rows.enabled
    profile.set_value(True)
    assert cols.enabled and rows.enabled


def test_colabel_profile_pdf_defaults_off_and_follows_3d_skeleton():
    controls = _controls(create_nb_colabel_tab, "/nb-colabel-profile")

    assert "Profile PDF" in controls
    assert "Profile Background" not in controls

    profile = controls["Profile PDF"]
    cols = controls["Profile Images Per Page (cols)"]
    rows = controls["Profile Images Per Page (rows)"]
    assert profile.value is False
    assert not profile.enabled and not cols.enabled

    controls["3D Skeleton"].set_value(True)
    # 3D on, but no PDF requested yet: the switch unlocks, the layout stays off.
    assert profile.enabled and not cols.enabled and not rows.enabled

    profile.set_value(True)
    assert cols.enabled and rows.enabled

    controls["3D Skeleton"].set_value(False)
    assert not profile.enabled and not cols.enabled and not rows.enabled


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


# ---------------------------------------------------------------------------
# What a run records must match what the enabled controls can do
# (NB-UI-02 / NB-UI-05 / NB-UI-06)
# ---------------------------------------------------------------------------

def _chip_input(client, label):
    return next(
        element for element in client.elements.values()
        if getattr(element, "chip_input", None) is not None
        and element.chip_input._props.get("label") == label
    )


def _run_tab(client, label, monkeypatch):
    """Click the tab's run button with the results panel stubbed; return the
    captured ``(tool_name, method_params)`` of that click."""
    captured = []

    async def fake_run(self, runner, tool_name, constructor_params,
                       method_name, method_params=None, output_dir=None):
        captured.append((tool_name, method_params))
        return {"returncode": 0, "files": [], "duration": 0,
                "cancelled": False, "output_folder": None}

    monkeypatch.setattr(OutputPanel, "run", fake_run)
    monkeypatch.setattr(OutputPanel, "set_running", lambda self, value: None)
    monkeypatch.setattr(OutputPanel, "set_status",
                        lambda self, status, color="grey": None)
    monkeypatch.setattr(OutputPanel, "clear", lambda self: None)
    monkeypatch.setattr(OutputPanel, "show_files",
                        lambda self, files, output_dir=None: None)
    button = next(
        element for element in client.elements.values()
        if type(element).__name__ == "Button"
        and getattr(element, "text", "") == label
    )
    click = next(
        listener for listener in button._event_listeners.values()
        if listener.type == "click"
    )
    handler = click.handler.__closure__[0].cell_contents
    result = handler()
    if asyncio.iscoroutine(result):
        asyncio.run(result)
    return captured


@pytest.fixture
def isolated_line_history(tmp_path, monkeypatch):
    monkeypatch.setattr(lhs, "_HISTORY_PATH", tmp_path / "line_history.json")


def test_find_neuron_run_records_the_effective_profile_flag(
        isolated_line_history, monkeypatch):
    client = Client(page("/nb-find-neuron-profile-payload"))
    with client:
        create_nb_find_neuron_tab()
    controls = _labelled_controls(client)
    _chip_input(client, "Driver Line Names").add_values(["L1"])

    (tool, params), = _run_tab(client, "Find EM Neurons", monkeypatch)
    assert tool == "nb_find_neuron"
    assert params["generate_individual_profiles"] == ["pdf"]
    assert params["pdf_images_per_page"] == (4, 3)

    controls["Visualize Top Neurons"].set_value(False)
    (tool, params), = _run_tab(client, "Find EM Neurons", monkeypatch)
    # Profile PDF is still checked, but nothing would render it: the run must
    # not claim a PDF it will not write.
    assert controls["Profile PDF"].value is True
    assert params["generate_individual_profiles"] is None
    assert params["visualize_top_n"] == 0


def test_colabel_run_records_the_effective_profile_flag(
        isolated_line_history, monkeypatch):
    client = Client(page("/nb-colabel-profile-payload"))
    with client:
        create_nb_colabel_tab()
    controls = _labelled_controls(client)
    _chip_input(client, "Driver Line Names").add_values(["L1", "L2"])

    (tool, params), = _run_tab(client, "Run Co-Labeling", monkeypatch)
    assert tool == "nb_colabel"
    assert params["generate_individual_profiles"] is None  # 3D Skeleton off

    controls["3D Skeleton"].set_value(True)
    (tool, params), = _run_tab(client, "Run Co-Labeling", monkeypatch)
    assert params["generate_individual_profiles"] is None  # no PDF requested
    assert params["visualize_top_n"] == 5

    controls["Profile PDF"].set_value(True)
    (tool, params), = _run_tab(client, "Run Co-Labeling", monkeypatch)
    assert params["generate_individual_profiles"] == ["pdf"]
    assert params["pdf_images_per_page"] == (3, 2)

    # NB-UI-05: the Advanced Visualization panel's Background is the one
    # background the run records.
    controls["Background"].set_value("black")
    (tool, params), = _run_tab(client, "Run Co-Labeling", monkeypatch)
    assert params["background_color"] == "black"
    assert params["visualization_settings"]["background_color"] == "black"

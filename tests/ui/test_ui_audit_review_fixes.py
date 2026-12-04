"""Regressions for the defects the 2026-12-04 review of the UI audit
2026-11-27 changeset confirmed.

Each test pins a behaviour that was wrong in the reviewed working tree:
the ``running()`` guard's status handling, the pre-run cancel window, and
the falsy-zero saved defaults in the shared pathfinding controls.
"""
import ast
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from ui.components.output_panel import OutputPanel  # noqa: E402
from ui.components.pathfinding_controls import _saved  # noqa: E402


@pytest.fixture
def panel():
    """A panel with no live NiceGUI client: status still tracks logically."""
    p = OutputPanel(title="Review", state_key="review")
    p._ui_alive = False
    return p


# --- running() status handling ---------------------------------------------

def test_early_return_does_not_leave_the_pill_running(panel):
    """A handler that returns before starting a run must not stay 'Running'."""
    with panel.running():
        return
    assert panel._status == "Idle"


def test_terminal_status_survives_the_guard(panel):
    """A completed run keeps 'Completed' when leaving the guard."""
    with panel.running():
        panel._run_started = True
        panel.set_status("Completed", "green")
    assert panel._status == "Completed"


def test_exception_while_running_marks_failed(panel):
    with panel.running():
        raise RuntimeError("payload assembly blew up")
    assert panel._status == "Failed"


def test_exception_after_a_terminal_status_keeps_it(panel):
    """A post-run display failure must not relabel a successful run."""
    with panel.running():
        panel._run_started = True
        panel.set_status("Completed", "green")
        raise RuntimeError("show_files blew up")
    assert panel._status == "Completed"


def test_cancelled_status_is_not_overwritten_by_the_guard(panel):
    with panel.running():
        panel._run_started = True
        panel.set_status("Cancelled", "orange")
        raise RuntimeError("teardown blew up")
    assert panel._status == "Cancelled"


# --- pre-run cancel window --------------------------------------------------

def test_cancel_before_registration_is_held(panel):
    """Cancel clicked during payload assembly is remembered, not dropped."""
    panel._run_id = None
    panel._cancel_current_run()
    assert panel._cancel_pending is True


def test_cancel_of_a_live_run_does_not_arm_the_pending_flag(panel, monkeypatch):
    from ui.components import output_panel as op

    monkeypatch.setattr(op.RUN_MANAGER, "request_cancel", lambda run_id: True)
    panel._run_id = "live-run"
    panel._cancel_current_run()
    assert panel._cancel_pending is False


def test_a_new_run_clears_a_stale_pending_cancel(panel):
    panel._cancel_pending = True
    panel.set_running(True)
    assert panel._cancel_pending is False


# --- falsy-zero saved defaults ---------------------------------------------

def test_saved_zero_is_not_rewritten_to_the_fallback(monkeypatch):
    from ui.components import pathfinding_controls as pc

    monkeypatch.setattr(pc, "get_user_default", lambda key: 0)
    assert _saved("type_min_ratio_adj", 0.01) == 0


def test_saved_zero_float_survives(monkeypatch):
    from ui.components import pathfinding_controls as pc

    monkeypatch.setattr(pc, "get_user_default", lambda key: 0.0)
    assert _saved("type_min_ratio_adj", 0.01) == 0.0


def test_unsaved_key_falls_back(monkeypatch):
    from ui.components import pathfinding_controls as pc

    monkeypatch.setattr(pc, "get_user_default", lambda key: None)
    assert _saved("scope_hard_cap", 6) == 6


# --- visualization run_panel return placement ------------------------------

def test_run_panel_returns_outside_the_running_guard():
    """The return must sit outside the `with`; inside it, a swallowed
    post-run failure turns the return into None and the caller's
    result["returncode"] raises TypeError."""
    source = (
        PROJECT_ROOT / "ui" / "tabs" / "visualization.py"
    ).read_text(encoding="utf-8")
    tree = ast.parse(source)
    funcs = [
        node for node in ast.walk(tree)
        if isinstance(node, ast.AsyncFunctionDef) and node.name == "run_panel"
    ]
    assert funcs, "run_panel not found in visualization.py"
    for func in funcs:
        for node in ast.walk(func):
            if not isinstance(node, ast.With):
                continue
            for inner in ast.walk(node):
                assert not (
                    isinstance(inner, ast.Return) and inner.value is not None
                ), f"run_panel returns from inside its running() guard (line {inner.lineno})"

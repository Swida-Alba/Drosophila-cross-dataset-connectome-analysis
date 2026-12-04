"""UI audit 2026-11-27, UI-011: `ui/` is pyflakes-clean.

The audit counted 23 pyflakes warnings across `ui/` — unused imports
(module-level and shadowed), unused locals bound by `with ui.row() as x:`
constructs, and dead `Dict` imports. Every one was either removed or was a
real bug caught (a duplicated probe import, a shadowed service import).
This gate keeps them at zero: the count is what `pyflakes ui/` prints, so
the test must stay in lockstep with the same tool, not a hand-rolled
subset of checks.

Skipped, not failed, when pyflakes is absent: the audit environment
(drocat-4.5.0) carries it, and a missing dev tool should not break the
suite for a runtime that never had the warnings to begin with.
"""
import ast
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

PROJECT_ROOT = Path(__file__).resolve().parents[2]
UI_ROOT = PROJECT_ROOT / "ui"


@pytest.mark.parametrize("path", sorted(UI_ROOT.rglob("*.py")),
                         ids=lambda p: p.relative_to(PROJECT_ROOT).as_posix())
def test_ui_module_is_pyflakes_clean(path):
    """Every file under ui/ passes pyflakes with zero messages."""
    checker = pytest.importorskip("pyflakes.checker")
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(path))
    messages = checker.Checker(tree, filename=str(path)).messages
    assert not messages, [
        f"{path.name}:{m.lineno}: {m.message % m.message_args}"
        for m in messages
    ]

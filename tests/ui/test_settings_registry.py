"""UI audit 2026-11-27, UI-002/UI-003: the settings registry is closed.

`DEFAULTS` and `DEFAULT_SETTING_SPECS` had drifted apart (18 spec-less
keys): keys seeded through `get_user_default` but never given a spec could
never be overridden — Settings offered nothing for them and
`set_user_default` rejected them outright, so the seeds were constants in
disguise. The keys nobody read were dead weight. Every test here is one of
those two leaks, closed:
- the type-pruned-lane knobs and the external scope table now carry specs
  (they are seeded by the shared pathfinding controls);
- Morphology's visualization seeds are read through `get_user_default`,
  so a saved override now reaches the tab;
- `type_validate_work_cap` was removed entirely — the engine never
  enforced it ("accepted but ignored" since introduction), so neither a
  DEFAULTS entry, nor a spec, nor a control exists;
- the F9 readout columns and the engine-owned route-lane constants carry
  no registry entries at all, by design.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import ui.config as cfg
from ui.components import pathfinding_controls as pc

# Keys the DEFAULTS dict intentionally does NOT carry (documented in the
# dict itself). Everything else must be offered as a setting.
INTENTIONALLY_UNSPECIFIED = frozenset()


@pytest.fixture
def cfg_file(monkeypatch, tmp_path):
    """A private local_config.json, so nothing touches the developer's."""
    path = tmp_path / "local_config.json"
    monkeypatch.setattr(cfg, "LOCAL_CONFIG_FILE", path)
    return path


def test_defaults_and_specs_name_the_same_keys():
    """The registry is closed: no unpersistable seed, no dead spec."""
    assert set(cfg.DEFAULTS) == set(cfg.DEFAULT_SETTING_SPECS)


def test_every_spec_is_renderable():
    """Every spec kind is one the Settings tab and coercion both know."""
    known = {"bool", "select", "combo", "text", "int", "float"}
    for key, spec in cfg.DEFAULT_SETTING_SPECS.items():
        assert spec["kind"] in known, (key, spec["kind"])
        assert spec["group"] in {
            gid for gid, _ in cfg.DEFAULT_SETTING_GROUPS
        }, key
        assert spec.get("label"), key
        assert spec.get("hint") is not None, key


def test_built_in_defaults_validate_against_their_own_specs():
    """A built-in that fails its own spec makes every override impossible."""
    for key, value in cfg.DEFAULTS.items():
        spec = cfg.DEFAULT_SETTING_SPECS[key]
        if spec["kind"] == "text" and not value:
            # A blank free-text built-in (the scope table) is the "no
            # override" state itself; coerce rightly refuses to save it.
            assert cfg._coerce_user_default(key, value) is None, key
            continue
        coerced = cfg._coerce_user_default(key, value)
        if spec["kind"] == "select":
            # select options may be a dict {engine: label}: coerce returns
            # the engine key, which must be one of them.
            options = spec["options"]
            if isinstance(options, dict):
                assert coerced in options, (key, coerced)
                continue
        assert coerced == value, (key, coerced, value)


def test_type_prune_basis_vocabulary_is_shared():
    """The panels and the registry select from one mapping (no drift)."""
    assert (cfg.DEFAULT_SETTING_SPECS["type_prune_basis"]["options"]
            is cfg.TYPE_PRUNE_BASIS_CHOICES
            is pc.TYPE_PRUNE_BASIS_CHOICES)
    assert set(pc._TYPE_PRUNE_BASIS_KEYS.values()) == set(
        cfg.TYPE_PRUNE_BASIS_CHOICES)


@pytest.mark.parametrize("key", [
    "type_prune_basis", "type_min_ratio_adj", "type_min_synapse",
    "type_min_wmax", "type_revisit_policy", "type_max_type_visits",
    "type_walk_cap", "scope_table",
])
def test_seeded_key_is_a_real_setting(key, cfg_file):
    """Save/reset round-trips for the previously unpersistable seeds."""
    assert key in cfg.DEFAULTS
    assert key in cfg.DEFAULT_SETTING_SPECS
    sample = {
        "type_prune_basis": "connection_ratio",
        "type_min_ratio_adj": 0.05,
        "type_min_synapse": 7,
        "type_min_wmax": 3,
        "type_revisit_policy": "simple",
        "type_max_type_visits": 4,
        "type_walk_cap": 4242,
        "scope_table": "/tmp/scope.csv",
    }[key]
    assert cfg.set_user_default(key, sample), key
    assert cfg.get_user_default(key) == sample, key
    assert cfg.has_user_default(key)
    assert cfg.reset_user_default(key)
    assert cfg.get_user_default(key) == cfg.DEFAULTS[key], key


def test_scope_table_blank_is_not_a_saved_default(cfg_file):
    assert not cfg.set_user_default("scope_table", "")
    assert not cfg.has_user_default("scope_table")
    assert cfg.get_user_default("scope_table") == cfg.DEFAULTS[
        "scope_table"]


def test_removed_knob_is_gone_everywhere():
    """type_validate_work_cap: no control, no spec, no default (UI-003)."""
    assert "type_validate_work_cap" not in cfg.DEFAULTS
    assert "type_validate_work_cap" not in cfg.DEFAULT_SETTING_SPECS
    source = Path(pc.__file__).read_text(encoding="utf-8")
    assert "type_validate_work_cap" not in source, (
        "the dead control reappeared in the shared pathfinding controls")


def test_engine_forced_constants_carry_no_entry():
    """F9 readouts and the route-lane constants are deliberately registry-less."""
    for key in ("min_ratio", "min_traversal_probability", "pathfinding",
                "type_prune_scope", "route_length_decay",
                "route_path_budget_per_pair_length", "route_top_m_base",
                "type_validate_work_cap"):
        assert key not in cfg.DEFAULTS, key
        assert key not in cfg.DEFAULT_SETTING_SPECS, key

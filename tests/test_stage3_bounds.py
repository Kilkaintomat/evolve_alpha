"""Task 7: env-driven VAL/TEST bounds + one-time TEST-unlock marker (run_stage3.py).

Two checks, both pollution-free (no ALPHA_* env mutation, no module reload):

1. `unlock_flag_path` is a pure helper -> `experiments/exp_<N>/test/UNLOCKED_ONCE.flag`.
2. stage3's VAL_START/GATE_START/GATE_END/TEST_START are the SAME objects
   `foundation.splits` exposes (identity, not equality), proof there is no local
   hardcoded shadow. This does NOT set any ALPHA_* env var and does NOT reload either
   module, unlike tests/test_splits_env.py, deliberately avoiding the module-state
   pollution earlier splits/walk-forward tasks hit.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_run_stage3():
    spec = importlib.util.spec_from_file_location(
        "run_stage3_under_test", ROOT / "scripts" / "run_stage3.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_unlock_flag_path():
    mod = _load_run_stage3()
    p = mod.unlock_flag_path(42)
    assert str(p).endswith("experiments/exp_42/test/UNLOCKED_ONCE.flag")
    assert p.parent.name == "test"
    assert p.name == "UNLOCKED_ONCE.flag"


def test_bounds_are_env_driven_identity():
    import foundation.splits as sp
    mod = _load_run_stage3()
    assert mod.VAL_START is sp.VAL_START
    assert mod.GATE_START is sp.GATE_START
    assert mod.GATE_END is sp.GATE_END
    assert mod.TEST_START is sp.TEST_START

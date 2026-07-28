import importlib, os
import pandas as pd

def _reload_splits():
    import foundation.splits as s
    return importlib.reload(s)

def test_defaults_are_p7_windows(monkeypatch):
    # П-7: FIT 2014-2022 / gate window 2023-2024 / deferred sample 2025-2026.
    for k in ("ALPHA_TRAIN_END", "ALPHA_VAL_START", "ALPHA_VAL_END",
              "ALPHA_GATE_START", "ALPHA_GATE_END"):
        monkeypatch.delenv(k, raising=False)
    s = _reload_splits()
    assert s.TRAIN_END == pd.Timestamp("2022-12-31")
    assert s.VAL_START == pd.Timestamp("2023-01-01")
    assert s.VAL_END == pd.Timestamp("2024-12-31")
    assert s.TEST_START == pd.Timestamp("2025-01-01")
    # the gate window is the whole VAL span: one admission, no combiner race (П-21)
    assert s.GATE_START == s.VAL_START
    assert s.GATE_END == s.VAL_END
    # windows do not overlap and the 2022 break sits inside the training window
    assert s.SIM_START < pd.Timestamp("2022-03-01") < s.TRAIN_END < s.VAL_START < s.TEST_START

def test_env_overrides_apply(monkeypatch):
    monkeypatch.setenv("ALPHA_TRAIN_END", "2021-12-31")
    monkeypatch.setenv("ALPHA_VAL_START", "2022-01-01")
    monkeypatch.setenv("ALPHA_VAL_END", "2023-12-31")
    s = _reload_splits()
    assert s.TRAIN_END == pd.Timestamp("2021-12-31")
    assert s.VAL_START == pd.Timestamp("2022-01-01")
    # sanity: FIT and VAL do not overlap
    assert s.TRAIN_END < s.VAL_START

import importlib, os
import pandas as pd

def _reload_splits():
    import foundation.splits as s
    return importlib.reload(s)

def test_defaults_are_wf_contour(monkeypatch):
    # 2026-07-23 scheme: FIT 2014-2021 / VAL 2022-2023 / TEST 2024+.
    for k in ("ALPHA_TRAIN_END", "ALPHA_VAL_START", "ALPHA_VAL_END", "ALPHA_V1_END",
              "ALPHA_V2_START", "ALPHA_GATE_START", "ALPHA_GATE_END"):
        monkeypatch.delenv(k, raising=False)
    s = _reload_splits()
    assert s.TRAIN_END == pd.Timestamp("2021-12-31")
    assert s.VAL_START == pd.Timestamp("2022-01-01")
    assert s.VAL_END == pd.Timestamp("2023-12-31")
    assert s.V1_END == pd.Timestamp("2022-12-31")
    assert s.V2_START == pd.Timestamp("2023-01-01")
    assert s.GATE_START == pd.Timestamp("2022-01-01")
    assert s.GATE_END == pd.Timestamp("2022-12-31")
    # FIT and VAL do not overlap; V1/V2 partition VAL
    assert s.TRAIN_END < s.VAL_START <= s.V1_END < s.V2_START <= s.VAL_END

def test_env_overrides_apply(monkeypatch):
    monkeypatch.setenv("ALPHA_TRAIN_END", "2021-12-31")
    monkeypatch.setenv("ALPHA_VAL_START", "2022-01-01")
    monkeypatch.setenv("ALPHA_VAL_END", "2023-12-31")
    monkeypatch.setenv("ALPHA_V1_END", "2022-12-31")
    monkeypatch.setenv("ALPHA_V2_START", "2023-01-01")
    s = _reload_splits()
    assert s.TRAIN_END == pd.Timestamp("2021-12-31")
    assert s.VAL_START == pd.Timestamp("2022-01-01")
    # sanity: FIT and VAL do not overlap
    assert s.TRAIN_END < s.VAL_START

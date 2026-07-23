import importlib
def _reload():
    import foundation.tz_walkforward as w
    return importlib.reload(w)

def test_defaults(monkeypatch):
    for k in ("ALPHA_WF_LOOKBACK","ALPHA_WF_TEST","ALPHA_WF_STEP"):
        monkeypatch.delenv(k, raising=False)
    w = _reload()
    assert w.MINI_TRAIN + w.VAL_LEN == 100
    assert w.MINITEST == 30 and w.STEP == 30

def test_env_windows(monkeypatch):
    monkeypatch.setenv("ALPHA_WF_LOOKBACK","252")
    monkeypatch.setenv("ALPHA_WF_TEST","63")
    monkeypatch.setenv("ALPHA_WF_STEP","63")
    w = _reload()
    assert w.MINI_TRAIN + w.VAL_LEN == 252
    assert w.MINITEST == 63 and w.STEP == 63

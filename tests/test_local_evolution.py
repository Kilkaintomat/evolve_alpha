"""Regression checks for the offline mutation boundary and direct HTTP request."""
import json
import sys
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from local_mutation import candidate_source, expression
from run_local_evolution import Model, archive


@pytest.mark.parametrize("text", ["parent", "SHIFT(parent, -1)", "TS_MAX(close, 9999)",
                                  "close.shift(-1)", "open('/tmp/result')", "not_an_operator(parent)"])
def test_reject_invalid_formula(text):
    with pytest.raises(ValueError):
        expression(text)


def test_child_of_child_preserves_parent_history():
    import pandas as pd
    from preflight import entrypoint
    import tempfile

    seed = 'def entrypoint(panel):\n    return panel["close"].unstack("secid")\n'
    child = candidate_source(seed, "-parent", 1)
    grandchild = candidate_source(child, "parent + close", 2)
    with tempfile.TemporaryDirectory() as folder:
        src = Path(folder) / "candidate.py"
        src.write_text(grandchild, encoding="utf-8")
        index = pd.MultiIndex.from_product([[1, 2], ["AA", "BB"]], names=["begin", "secid"])
        panel = pd.DataFrame({"close": [1., 3., 2., 4.]}, index=index)
        assert (entrypoint(src)(panel) == 0).all().all()


def test_best_valid_entry_per_cell():
    def row(ident, value):
        return dict(id=ident, fitness=value, status="scored", cell=[1, 2, 3])
    assert [r["id"] for r in archive([row("seed", -2), {"status": "rejected"}, row("child", -1)])] == ["child"]


def test_openrouter_compatible_call_can_change_model_and_endpoint(monkeypatch):
    seen = []
    def reply(request):
        seen.append((request.url.path, json.loads(request.content)["model"], request.headers["authorization"]))
        return httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {
            "content": '{"expression":"RANK(parent)"}'}}]})
    client = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda **kw: client(transport=httpx.MockTransport(reply), **kw))
    monkeypatch.setenv("LOCAL_TEST_KEY", "test-only")
    model = Model({"base_url": "http://model.invalid/v1", "api_key_env": "LOCAL_TEST_KEY"}, "bank-model")
    try:
        assert model.propose([{"role":"user", "content":"one candidate"}]) == "RANK(parent)"
    finally:
        model.close()
    assert seen == [("/v1/chat/completions", "bank-model", "Bearer test-only")]

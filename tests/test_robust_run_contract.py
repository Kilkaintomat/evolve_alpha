"""Check the actual model-facing contract against the robust metric semantics."""
import importlib.util
import json
from pathlib import Path
import pytest
import yaml
from foundation.development_protocol import make_manifest


@pytest.fixture
def built(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location("robust_builder_test", root / "scripts/build_run_contract.py")
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    manifest = make_manifest()
    path = tmp_path / "split.json"
    path.write_text(json.dumps(manifest))
    for key, value in {"ALPHA_ROBUST_PROTOCOL": "1", "ALPHA_ROBUST_MANIFEST": str(path),
                       "ALPHA_ANNUAL_BARS": "2458", "ALPHA_EVAL_HORIZON_BARS": "10",
                       "ALPHA_TK_REBALANCE": "10"}.items():
        monkeypatch.setenv(key, value)
    out = tmp_path / "contract"
    info = builder.build_contract(fitness="f2_ic", pool="alpha_448_hourly", out=out,
                                  src=builder.DEFAULT_SRC, contour="intraday_hour")
    return (out / "task_description.txt").read_text(), yaml.safe_load((out / "metrics.yaml").read_text()), info, manifest


def test_model_sees_frozen_block_protocol_without_legacy_selection(built):
    text, _, info, manifest = built
    assert "All 24 evolution quarters are required" in text
    assert "at least 21/28" in text
    assert "Only frozen evolution blocks contribute" in text
    assert "Admission reads the ABSOLUTE" not in text
    assert "Rosenblatt" not in text
    assert "clone gates collapse" not in text
    assert json.loads(text.split("FROZEN DEVELOPMENT PROTOCOL\n")[1]) == manifest
    assert info["robust_protocol_sha256"] == manifest["sha256"]


def test_model_metrics_match_raw_book_and_disabled_diagnostics(built):
    _, card, _, _ = built
    specs = card["specs"]
    assert specs["fitness"]["is_primary"]
    assert specs["sharpe"]["description"].startswith("Raw B1")
    assert "sample SD" in specs["sharpe"]["description"]
    assert "actual B1" in specs["signal_turnover_ann"]["description"]
    assert "not Pearson" in specs["ic"]["description"]
    for key in specs:
        if key.startswith("b2_") or key in {"rank_icir_recency", "martin_recency", "clone_rejected"}:
            assert specs[key]["include_in_prompts"] is False
            assert "Not evaluated" in specs[key]["description"]

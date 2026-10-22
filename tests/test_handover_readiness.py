"""Regressions for a standalone checkout, data contracts and trustworthy report curves."""
import asyncio
import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src/gigaevo_core")]
import run_config
from foundation.curve_checks import check_curve
from foundation.data_schema import derive_price_features, factor_frame, validate_panel


@pytest.mark.parametrize("config", [
    {"book_fitness": {"fee_bps": -1}}, {"book_fitness": {"tk_topk": 0}},
    {"universe": {"min_traded_frac": 1.1}}, {"universe": {"participation": "oops"}},
    {"postrun": {"no_postrun": "false"}}, {"evolution": {"epochs": True}},
    {"book_fitness": {"tk_topk": 2, "tk_ndrop": 3}},
    {"evolution": {"archive_grid": [8, 10]}}, {"llm": {"temperature": float("nan")}},
    {"data": {"test_start": "2023-01-01"}},
])
def test_invalid_config_rejected_before_launch(config):
    with pytest.raises(SystemExit):
        run_config.render(config)


def panel(n=320):
    dates = pd.bdate_range("2019-01-01", periods=n)
    idx = pd.MultiIndex.from_product([dates, ["A", "B"]], names=["begin", "secid"])
    p = pd.DataFrame({"close": 100 + np.arange(len(idx)) * 0.03, "dividend": 0.0}, index=idx)
    p.loc[(dates[min(200, n - 1)], "A"), "dividend"] = 2.0
    return p


def test_derived_columns_causal_and_consistent():
    raw = panel()
    full = derive_price_features(raw)
    cut = derive_price_features(raw.iloc[:500])
    pd.testing.assert_frame_equal(full.loc[cut.index], cut)
    ret = full.adj_close.unstack().pct_change(fill_method=None)
    np.testing.assert_allclose(ret, full.ret.unstack(), atol=1e-12, equal_nan=True)


def test_duplicates_missing_fields_and_timezone_fail_clearly():
    p = panel(3)
    with pytest.raises(ValueError, match="duplicate"):
        validate_panel(pd.concat([p, p.iloc[:1]]))
    with pytest.raises(ValueError, match="missing columns: volume"):
        validate_panel(p, required=["volume"])
    p.index = pd.MultiIndex.from_arrays([p.index.get_level_values(0).tz_localize("UTC"), p.index.get_level_values(1)], names=p.index.names)
    with pytest.raises(ValueError, match="timezone-naive"):
        validate_panel(p)


def test_alpha_output_cannot_introduce_unknown_securities():
    p = panel(3)
    with pytest.raises(ValueError, match="absent from"):
        factor_frame(p, pd.DataFrame(1.0, index=p.index.levels[0], columns=["UNKNOWN"]))


def test_active_hydra_pipeline_target_is_shipped():
    from hydra import compose, initialize_config_dir
    from hydra.utils import get_class
    from gigaevo.entrypoint.default_pipelines import ContextPipelineBuilder
    with initialize_config_dir(version_base=None, config_dir=str(ROOT / "src/gigaevo_core/config")):
        cfg = compose(config_name="config", overrides=["experiment=alpha_factors", "llm=openrouter"])
        assert issubclass(get_class(cfg.pipeline_builder._target_), ContextPipelineBuilder)


def test_prefix_stage_rejects_leak_and_accepts_causal_output():
    from alpha_pipeline.prefix_stage import PrefixConsistencyStage
    from gigaevo.programs.stages.common import Box
    from gigaevo.programs.program import Program
    full = pd.DataFrame({"A": np.arange(100.)}, index=pd.bdate_range("2020-01-01", periods=100))
    for prefix, ok in ((full.iloc[:80], True), (full.iloc[:80] + 1, False)):
        stage = PrefixConsistencyStage(timeout=5)
        stage.attach_inputs({"full": Box(data=full), "prefix": Box(data=prefix)})
        out = asyncio.run(stage.compute(Program(code="def entrypoint(panel): return panel"))).data
        assert out["prefix_ok"] == float(ok)
        if not ok:
            assert out["is_valid"] == 0 and out["fitness"] < 0


def test_sliced_backtest_keeps_initial_entry_commission():
    from factor_portfolio.topk_sim import simulate_topk_dropout
    p = panel(4).assign(ret=0.0, ruonia=0.0)
    f = p.close.unstack()
    sim = simulate_topk_dropout(f, p, k=1, n_drop=1, fee=0.01, sim_start=f.index[1])
    assert sim["equity"].iloc[0] < 1
    assert sim["net_pnl"] == pytest.approx(sim["equity"].iloc[-1] - 1)
    assert sim["max_drawdown"] > 0
    assert check_curve(sim["net"], sim["equity"])["accumulation_ok"]


def test_curve_rejects_window_reset_and_duplicate_dates():
    r = pd.Series([0.01, -0.02, 0.03], index=pd.bdate_range("2020-01-01", periods=3))
    with pytest.raises(ValueError, match="equity differs"):
        check_curve(r, pd.Series([1.01, 1, 1.03], index=r.index))
    with pytest.raises(ValueError, match="unique and sorted"):
        check_curve(pd.concat([r, r.iloc[:1]]))


def test_custom_llm_factory_receives_contract_without_openrouter(monkeypatch):
    from alpha_runtime import llm
    module = ModuleType("example_server_adapter")
    module.build = lambda **kw: SimpleNamespace(settings=kw, invoke=lambda *a, **k: "OK",
                                              ainvoke=lambda *a, **k: None, with_structured_output=lambda s: s)
    monkeypatch.setitem(sys.modules, module.__name__, module)
    monkeypatch.setattr(llm, "settings", lambda: {"factory": "example_server_adapter:build"})
    result = llm.create_llm("server-model", 0.5, 100, 10)
    assert result.client.settings["model"] == "server-model" and result.client.settings["max_tokens"] == 100
    assert result.get_last_model() == "server-model" and result.invoke("ping") == "OK"


def test_plot_boundaries_match_protocol_and_clear_previous_holdout():
    from foundation.splits import TEST_START
    import plot_tk_mix as p
    p.build_spans(include_holdout=True)
    assert p.SPANS["test"][0] == TEST_START
    p.build_spans()
    assert "test" not in p.SPANS


def test_archive_export_preserves_config_and_other_results(tmp_path, monkeypatch):
    import build_experiment as exporter
    monkeypatch.setattr(exporter, "EXPERIMENTS_DIR", tmp_path)
    monkeypatch.setattr(exporter, "load_programs", lambda *a: [])
    monkeypatch.setattr(exporter, "load_done_ids", lambda *a: set())
    d = tmp_path / "exp_999"
    d.mkdir()
    for name in ("run_config.yaml", "finale_config.yaml", "REPORT.md"):
        (d / name).write_text("preserve me")
    (d / "initial_seeds").mkdir()
    (d / "initial_seeds/a.py").write_text("seed")
    exporter.build(999, redis_db=0)
    assert (d / "run_config.yaml").read_text() == "preserve me"
    assert (d / "initial_seeds/a.py").read_text() == "seed"

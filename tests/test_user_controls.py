"""Objective, cost, portfolio and NHF contracts exercised independently of the engine."""
import io
import json
from pathlib import Path
import sys
import tarfile

import numpy as np
import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from foundation.objective import load_objective, evaluate_objective, objective_fingerprint
from foundation.nhf import hourly_feature, export_features
from factor_research.signal_correlation import signal_correlations
from test_exp44_transfers import bars, strategy


@pytest.mark.parametrize("value", [True, float("nan"), float("inf"), [1.0], "1"])
def test_custom_score_rejects_nonfinite_or_nonscalar(value):
    with pytest.raises(ValueError, match="finite number"):
        evaluate_objective(lambda **kwargs: value)


def test_custom_snapshot_and_fingerprint(tmp_path, monkeypatch):
    import build_run_contract as builder
    source = tmp_path / "score.py"
    source.write_text('DESCRIPTION = "example score"\ndef evaluate(*, metrics, factor, panel, returns):\n    return 7.0\n')
    monkeypatch.setenv("ALPHA_FITNESS_METRIC", "custom")
    monkeypatch.setenv("ALPHA_OBJECTIVE_FILE", str(source))
    before = objective_fingerprint()
    out = tmp_path / "contract"
    builder.build_contract(fitness="custom", fitness_book="b2", pool="examples", out=out,
                           src=ROOT / "src/alpha_factors")
    assert (out / "custom_objective.py").read_bytes() == source.read_bytes()
    source.write_text(source.read_text().replace("7.0", "9.0"))
    assert objective_fingerprint() != before
    assert load_objective(out / "custom_objective.py")[0](metrics={}, factor=None, panel=None, returns={}) == 7
    monkeypatch.setenv("ALPHA_OBJECTIVE_FILE", str(out / "custom_objective.py"))
    # Rebuilding from its own snapshot must read the source before wiping the directory.
    builder.build_contract(fitness="custom", pool="examples", out=out, src=ROOT / "src/alpha_factors")
    assert objective_fingerprint() == before
    source.write_text('DESCRIPTION="bad"\ndef evaluate(value): return value\n')
    with pytest.raises(ValueError, match="keywords"):
        load_objective(source)


def test_custom_is_final_score_without_implicit_regularizer(tmp_path, monkeypatch):
    import make_demo_data
    monkeypatch.setattr(make_demo_data, "ROOT", tmp_path)
    make_demo_data.main()
    import alpha_factors.validate as validator
    panel = pd.read_parquet(tmp_path / "data/demo/train.parquet")
    factor = panel.close.unstack().pct_change(20, fill_method=None)
    def custom(**context):
        assert context["metrics"]["turnover_reg"] > 0
        assert set(context["returns"]) == {"b1", "b2"}
        assert context["panel"].index.equals(panel.index)
        return 17.25
    monkeypatch.setattr(validator, "FITNESS_METRIC", "custom")
    monkeypatch.setattr(validator, "CUSTOM_OBJECTIVE", custom)
    result = validator.validate(panel, factor, strict=True)
    assert result["is_valid"] == 1
    assert result["fitness"] == result["fitness_core"] == 17.25


def test_vwap_cost_modes_keep_orders_and_reconcile_pnl():
    from factor_portfolio.vwap_execution import simulate_vwap
    panel, signal = bars(5)
    panel.loc[(signal.index[3], "B"), "dividend"] = 4.
    st = strategy()
    st["costs"].update(fee=.001, spread_bps=2., borrow_rate_annual=.1)
    net = simulate_vwap(signal, panel, signal.notna(), st, cost_mode="net")
    gross = simulate_vwap(signal, panel, signal.notna(), st, cost_mode="gross")
    pd.testing.assert_frame_equal(net["orders"], gross["orders"])
    np.testing.assert_allclose(net["daily"].dividend_cash, gross["daily"].dividend_cash)
    costs = net["daily"][["commission", "spread", "borrow"]].sum(axis=1)
    np.testing.assert_allclose((gross["daily"].r - net["daily"].r) * st["capital_rub"], costs, atol=1e-12)
    assert gross["daily"][["commission", "spread", "borrow"]].eq(0).all().all()


def test_b1_b2_cost_switch_matches_zero_fee(monkeypatch):
    from factor_portfolio import topk_sim as b1, beta_neutral as b2
    p, f = bars(8)
    monkeypatch.setattr(b1, "apply_universe", lambda f, p: f)
    monkeypatch.setattr(b1, "position_cap", lambda p: p.close.unstack() * 0 + 1)
    net = b1.simulate_topk_dropout(f, p, k=1, fee=.01, cost_mode="net")
    gross = b1.simulate_topk_dropout(f, p, k=1, fee=.01, cost_mode="gross")
    free = b1.simulate_topk_dropout(f, p, k=1, fee=0, cost_mode="net")
    pd.testing.assert_series_equal(gross["net"], free["net"])
    assert gross["net"].sum() > net["net"].sum()
    dates, names = f.index, list("ABCDEF")
    idx = pd.MultiIndex.from_product([dates, names], names=["begin", "secid"])
    panel = pd.DataFrame(dict(ret=0., value=1e6, close=100.), index=idx)
    factor = pd.DataFrame([range(6)] * len(dates), index=dates, columns=names)
    monkeypatch.setattr(b2, "market_return", lambda p: pd.Series(0., index=dates))
    monkeypatch.setattr(b2, "liquid_mask", lambda p: p.close.unstack().notna())
    monkeypatch.setattr(b2, "shrink_beta", lambda ret, mkt: ret * 0 + 1)
    results = [b2.simulate_beta_neutral(factor, panel, top_k=2, fee=.01, cost_mode=m) for m in ("net", "gross")]
    pd.testing.assert_frame_equal(results[0].weights, results[1].weights)
    assert results[1].net.sum() == 0 and results[0].net.sum() < 0


@pytest.mark.parametrize("mode", ["full", "tails"])
def test_tail_union_matches_pairwise_pearson_of_raw_values(mode):
    rng = np.random.default_rng(7)
    x = rng.lognormal(size=(7, 30))
    x[2, :5], x[3, 6:10], x[6] = np.nan, np.nan, 1.
    result = signal_correlations(x, mode=mode, k=3, min_names=4)
    for i in range(7):
        for j in range(7):
            mask = np.isfinite(x[i]) & np.isfinite(x[j])
            if mode == "tails":
                union = set()
                for row in (x[i], x[j]):
                    finite = np.flatnonzero(np.isfinite(row))
                    ordered = finite[np.argsort(row[finite], kind="stable")]
                    union.update(np.r_[ordered[:3], ordered[-3:]])
                mask &= np.isin(np.arange(30), list(union))
            if mask.sum() >= 4 and x[i, mask].std() > 1e-12 and x[j, mask].std() > 1e-12:
                assert result[i, j] == pytest.approx(np.corrcoef(x[i, mask], x[j, mask])[0, 1], abs=1e-12)
            else:
                assert np.isnan(result[i, j])
    short = signal_correlations(x[:, :4], mode="tails", k=3, min_names=2)
    assert np.isnan(short).all()


def test_nhf_availability_prefix_and_missing_values():
    index = pd.date_range("2023-01-09 10:00", periods=6, freq="30min", tz="Europe/Moscow")
    source = pd.DataFrame({"A": [1, 3, 5, 7, np.nan, np.nan]}, index=index)
    hour = hourly_feature(source, "flow_imbalance")
    assert hour.loc["2023-01-09 10:00", "A"] == 1  # available at 11:00 exactly
    assert hour.loc["2023-01-09 11:00", "A"] == 4  # starts 10:30 and 11:00
    assert np.isnan(hour.iloc[-1, 0])  # never forward-fill a missing interval
    assert hourly_feature(source, "trade_count").loc["2023-01-09 11:00", "A"] == 8
    prefix = hourly_feature(source.iloc[:3], "flow_imbalance")
    pd.testing.assert_frame_equal(prefix, hour.loc[prefix.index], check_freq=False)
    for bad in (source.set_axis(index.tz_localize(None)), pd.concat([source, source.iloc[:1]])):
        with pytest.raises(ValueError):
            hourly_feature(bad, "flow_imbalance")


def test_tail_correlation_ignores_raw_signal_scale():
    x = np.array([[0., 3., 2., 1., 7., 9.], [9., 4., 8., 2., 1., 3.]])
    shifted = x * np.array([[1e8], [1e-10]]) + np.array([[1e12], [.001]])
    np.testing.assert_allclose(signal_correlations(x, mode="tails", k=2, min_names=4),
                               signal_correlations(shifted, mode="tails", k=2, min_names=4), atol=1e-9)


def test_nhf_excludes_day_lookahead_and_binds_metadata(tmp_path):
    from prepare_nhf import prepare
    from foundation.panel_contract import write_certificate, verify_certificate
    source = tmp_path / "source/trades/parquet"
    source.mkdir(parents=True)
    f = pd.DataFrame({"A": [1., 3.]}, index=pd.date_range("2020-01-01 10:00", periods=2, freq="30min", tz="Europe/Moscow"))
    for name in ("flow_imbalance", "sweep_slippage"):
        f.to_parquet(source / f"{name}.parquet")
    archive = tmp_path / "features.tar"
    with archive.open("wb") as out:
        export_features(tmp_path / "source", out)
    with tarfile.open(archive) as tar:
        assert not any("sweep_slippage.parquet" in name for name in tar.getnames())
    panel_dir = tmp_path / "panel"
    panel_dir.mkdir()
    p, _ = bars(3)
    p.index = pd.MultiIndex.from_arrays([p.index.get_level_values(0) + pd.Timedelta(hours=10),
                                       p.index.get_level_values(1)], names=p.index.names)
    for part in ("train", "val", "test"):
        p.to_parquet(panel_dir / f"{part}.parquet")
    write_certificate(panel_dir, contour="intraday_hour")
    out = tmp_path / "joined"
    prepare(panel_dir, archive, out)
    joined = pd.read_parquet(out / "train.parquet")
    pd.testing.assert_frame_equal(joined[p.columns], p)
    assert joined.loc[(pd.Timestamp("2020-01-01 10:00"), "A"), "nhf_trades_flow_imbalance"] == 1
    assert joined.xs("B", level="secid").nhf_trades_flow_imbalance.isna().all()
    verify_certificate(out, required=True)
    (out / "nhf_columns.json").write_text("{}")
    with pytest.raises(ValueError, match="changed"):
        verify_certificate(out)


def test_all_admitted_uses_eleven_signals_without_monthly_warmup(tmp_path, monkeypatch):
    import stage_finale as stage
    p, f = bars(12)
    monkeypatch.setattr(stage, "EXPERIMENTS", tmp_path)
    monkeypatch.setattr(stage, "load_panel", lambda _: p)
    monkeypatch.setattr(stage, "liquid_mask", lambda _: f.notna())
    monkeypatch.setattr(stage, "_plot", lambda *args: args[3].write_text("plot fixture"))
    monkeypatch.setattr(stage, "WINDOWS", {"fixture": ("2020-01-01", "2020-02-01")})
    monkeypatch.setenv("ALPHA_REPORT_COSTS", "both")
    exp = tmp_path / "exp_1"
    ids = [str(i) for i in range(11)]
    for fid in ids:
        dest = exp / "all_elites" / fid
        dest.mkdir(parents=True)
        (dest / "strategy.py").write_text('def entrypoint(panel):\n    return panel.close.unstack().mul([2, 1])\n')
    (exp / "selection_no_cluster.json").write_text(json.dumps({"admitted": ids}))
    config = yaml.safe_load((ROOT / "configs/variants/finale.yaml").read_text())
    st = config["strategy"]
    st.update(strategy())
    st["book"]["untradable"] = "freeze"
    st["selection"].update(mode="all_admitted", min_ic_names=2)
    (exp / "finale_config.yaml").write_text(yaml.safe_dump(config))
    assert stage.main(["--exp", "1"]) == 0
    status = json.loads((exp / "finale/status.json").read_text())
    assert status["status"] == "ok" and len(status["curves"]) == 2
    selection = pd.read_csv(exp / "finale/selections.csv")
    assert selection.iloc[0]["выбрано"] == 11
    assert set(selection.iloc[0]["список"].split()) == set(ids)
    (exp / "all_elites/0/strategy.py").write_text("raise ValueError('broken')")
    assert stage.main(["--exp", "1"]) == 1
    assert "все допущенные" in json.loads((exp / "finale/status.json").read_text())["reason"]
    st["selection"]["mode"] = "monthly_top"
    (exp / "finale_config.yaml").write_text(yaml.safe_dump(config))
    assert stage.main(["--exp", "1"]) == 1
    assert json.loads((exp / "finale/status.json").read_text())["status"] == "failed"


def test_refresh_exports_archived_helper_to_all_plot_subprocesses(tmp_path, monkeypatch):
    import subprocess
    import refresh_plots
    monkeypatch.setattr(refresh_plots, "ROOT", tmp_path)
    contract = tmp_path / "src/alpha_factors_run/exp7"
    contract.mkdir(parents=True)
    (contract / "helper.py").write_text("ARCHIVED_VALUE = 73\n")
    experiment = tmp_path / "experiments/exp_7"
    experiment.mkdir(parents=True)
    (experiment / "run_meta.json").write_text(json.dumps({"panel_dir": "unused", "fitness": "f2_ic", "exp_id": 7}))
    env = refresh_plots.run_env(experiment)
    result = subprocess.run([sys.executable, "-c", "from helper import ARCHIVED_VALUE; assert ARCHIVED_VALUE == 73"],
                            env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr

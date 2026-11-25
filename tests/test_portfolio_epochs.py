import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pandas as pd

from alpha_runtime.portfolio_epochs import PortfolioEpochEngine, SteadyStateEvolutionEngine
import portfolio_epochs as monitor


def test_only_completed_intervals_are_published(monkeypatch, tmp_path):
    engine = object.__new__(PortfolioEpochEngine)
    engine._inputs, engine._interval = tmp_path, 2
    engine.metrics = SimpleNamespace(total_generations=0)
    engine._ss_config = SimpleNamespace(max_generations=3)
    candidate = SimpleNamespace(short_id="12345678", code="alpha", metrics={"is_valid": 1},
                                lineage=SimpleNamespace(parents=[]))
    engine.storage = SimpleNamespace(get_ids_by_status=AsyncMock(return_value=["p"]),
                                     get_all_program_ids=AsyncMock(return_value=["p", "unfinished"]),
                                     mget=AsyncMock(return_value=[candidate]))
    engine.strategy = SimpleNamespace(get_program_ids=AsyncMock(return_value=["p"]))
    monkeypatch.setattr(SteadyStateEvolutionEngine, "_refresh_archive_programs", AsyncMock())
    async def refresh(self):
        await self._refresh_archive_programs()
        assert not (tmp_path / "00000002.json").exists()
        self.metrics.total_generations += 1
    monkeypatch.setattr(SteadyStateEvolutionEngine, "_epoch_refresh", refresh)

    asyncio.run(engine._epoch_refresh())
    engine.storage.mget.assert_not_awaited()
    asyncio.run(engine._epoch_refresh())
    engine.storage.mget.assert_awaited_once()
    snapshot = json.loads((tmp_path / "00000002.json").read_text())
    assert snapshot["programs_stored"] == 2 and snapshot["epoch"] == 2
    assert [f["id"] for f in snapshot["factors"]] == ["12345678"]


def test_stages_reuse_portfolio_and_keep_empty_point(monkeypatch, tmp_path):
    import run_stage2
    import stage_finale

    root = tmp_path / "portfolio_epochs"
    inputs = root / "inputs"
    inputs.mkdir(parents=True)
    (tmp_path / "run_meta.json").write_text("{}")
    calls, trials = [], []
    def admission(argv, *, out_dir, archive, factor_cache):
        rows, meta = archive
        n = meta["programs_stored"]
        trials.append(n)
        ids = [rows[0]["id"]] if n < 9 else []
        (out_dir / "stage2_report.json").write_text(json.dumps({"admitted": ids, "funnel": {}}))
    def finale(argv, *, exp_dir, factor_codes, development_windows):
        ids = stage_finale.admitted_ids(exp_dir)
        calls.append(ids)
        out = exp_dir / "finale"
        out.mkdir()
        (out / "status.json").write_text(json.dumps({"status": "ok" if ids else "skipped"}))
        if ids:
            name = "all"
            (out / "journals.json").write_text(json.dumps({name: "portfolio_1_net"}))
            pd.DataFrame([{"сигнал": name, "cost_mode": "net", "окно": label, "Sharpe": s}
                          for label, s in ((stage_finale.FIT_LABEL, 2), (stage_finale.VAL_LABEL, 1))]
                         ).to_csv(out / "metrics.csv", index=False)
        return 0
    monkeypatch.setattr(run_stage2, "main", admission)
    monkeypatch.setattr(stage_finale, "main", finale)
    for epoch, n in enumerate([4, 6, 9], 1):
        (inputs / f"{epoch:08d}.json").write_text(json.dumps({"epoch": epoch, "programs_stored": n,
            "factors": [{"id": "abc", "code": "a", "metrics": {"sharpe": 1}}]}))
    def stopped(pid, signal):
        raise ProcessLookupError
    monkeypatch.setattr(monitor.os, "kill", stopped)
    assert monitor.watch(tmp_path, 1, "ensemble", 1) == 0
    assert monitor.watch(tmp_path, 1, "ensemble", 1) == 0
    assert trials == [4, 6, 9] and calls == [["abc"], []]
    curve = pd.read_csv(tmp_path / "monitor/quality_curve.csv")
    assert curve.epoch.tolist() == [1, 2, 3]
    assert curve["portfolio_1_net.Sharpe.val_over_is"].iloc[:2].tolist() == [0.5, 0.5]
    assert curve.status.iloc[2] == "no_admitted" and pd.isna(curve.evolution_sharpe.iloc[2])


def test_cutout_curve_uses_admission_blocks_and_excludes_embargo(monkeypatch):
    from foundation.block_geometry import BlockGeometry
    from foundation.splits import SIM_START

    dates = pd.bdate_range(SIM_START, periods=60)
    window = f"{dates[20].date()}:{dates[30].date()}"
    monkeypatch.setenv("ALPHA_FIT_EXCLUDE", window)
    monkeypatch.setenv("ALPHA_FIT_EXCLUDE_EMBARGO", "2")
    monkeypatch.delenv("ALPHA_CAMPAIGN_TEST", raising=False)
    geometry = BlockGeometry.from_env()
    windows = monitor.development_windows(dates)
    assert windows["VAL"].equals(geometry.gate_dates(dates))
    assert not windows["IS"].intersection(dates[18:33]).size
    assert len(windows["VAL"]) and len(windows["IS"])


def test_cli_interval_is_opt_in_and_forwards_to_tmux():
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    env = dict(monitor.os.environ, ALPHA_PYTHON=sys.executable)
    cmd = ["bash", "scripts/run_alpha.sh", "--name", "982599", "--dry-run"]
    def launch(*extra):
        return subprocess.run([*cmd, *extra], cwd=root, env=env, text=True, capture_output=True)
    assert launch("--portfolio-every-epochs", "0").returncode != 0
    off = launch()
    assert off.returncode == 0 and "PortfolioEpochEngine" not in off.stdout
    on = launch("--portfolio-every-epochs", "3")
    assert on.returncode == 0, on.stderr
    assert "PortfolioEpochEngine" in on.stdout and "--portfolio-every-epochs 3" in on.stdout


def test_drawdown_starts_at_initial_capital_and_metrics_use_full_turnover():
    import math
    import stage_finale
    from foundation.annualization import ANNUAL_BARS

    idx = pd.date_range("2022-01-10", periods=4)
    returns = pd.Series([-0.10, 0.20, -0.06, -0.10], index=idx)
    turnover = pd.Series([0.4, 0.4, 0, 0.2], index=idx)
    assert stage_finale.drawdown_pct(returns).round(8).tolist() == [-10.0, 0.0, -6.0, -16.0]
    values = stage_finale.stats(returns, turnover, returns * 0)
    assert math.isclose(values["MDD, %"], -16)
    assert math.isclose(values["P&L/оборот, б.п."], -600)
    assert math.isclose(values["Sortino"], returns.mean() * math.sqrt(ANNUAL_BARS) /
                        math.sqrt((0.10**2 + 0.06**2 + 0.10**2) / 4))
    assert pd.isna(stage_finale.stats(returns,turnover * 0,returns * 0)["P&L/оборот, б.п."])


def test_opened_holdout_each_library_member_once_and_only_champion_journal():
    from run_stage3 import _holdout_member_cards

    calls = []
    def card(fid, keep_daily):
        calls.append((fid, keep_daily))
        if fid == "broken":
            raise ValueError("no signal")
        return {"net_pnl": len(fid)}
    cards = _holdout_member_cards(["best", "broken", "other"], card)
    assert calls == [("best", True), ("broken", False), ("other", False)]
    assert cards == {"best": {"net_pnl": 4}, "broken": {"error":"no signal"}, "other":{"net_pnl":5}}

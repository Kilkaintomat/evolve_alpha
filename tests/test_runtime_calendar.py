"""Execution calendar, independent API transport and launch controls."""
import asyncio
import json
from pathlib import Path
import subprocess

import numpy as np
import pandas as pd
import pytest
from pydantic import BaseModel, ValidationError

from alpha_runtime.llm_transport import TransportChat
from foundation.trading_calendar import trading_mask, metric_mask, block_exits
from test_exp44_transfers import strategy


class Reply(BaseModel):
    code: str


class Transport:
    def __init__(self):
        self.requests = []
        self.active = self.peak = 0

    def complete(self, request):
        self.requests.append(request)
        return dict(content=json.dumps({"code": request["messages"][-1]["content"]}),
                    usage={"prompt_tokens": 2, "completion_tokens": 3, "total_tokens": 5})

    async def acomplete(self, request):
        self.active += 1
        self.peak = max(self.peak, self.active)
        try:
            await asyncio.sleep(.005)
            return self.complete(request)
        finally:
            self.active -= 1


def chat(transport):
    return TransportChat(transport, model="private-model", temperature=.1,
                         max_tokens=100, request_timeout=10)


def test_transport_structured_sync_async_concurrency_and_usage():
    transport = Transport()
    client = chat(transport)
    assert client.invoke("sync").response_metadata["token_usage"]["total_tokens"] == 5
    structured = client.with_structured_output(Reply, include_raw=True)
    async def run():
        return await asyncio.gather(*(structured.ainvoke(str(i)) for i in range(12)))
    replies = asyncio.run(run())
    assert [r["parsed"].code for r in replies] == list(map(str, range(12)))
    assert transport.peak == 12
    assert transport.requests[-1]["response_schema"] == Reply.model_json_schema()
    assert transport.requests[0]["response_schema"] is None


@pytest.mark.parametrize("result", [{}, {"content": None}, {"content": ""}, {"content": "{}", "finish_reason": "length"}])
def test_transport_does_not_accept_empty_or_truncated_response(result):
    with pytest.raises(ValueError):
        TransportChat.response(result)


def test_invalid_structured_json_and_cancellation_are_not_swallowed():
    transport = Transport()
    transport.complete = lambda request: {"content": '{"wrong": "field"}'}
    with pytest.raises(ValidationError):
        chat(transport).with_structured_output(Reply).invoke("hi")
    async def run():
        task = asyncio.create_task(chat(transport).ainvoke("hi"))
        await asyncio.sleep(0)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert transport.active == 0
    asyncio.run(run())


def sunday_panel():
    dates = pd.date_range("2023-01-05", periods=6)  # Thursday through Tuesday
    idx = pd.MultiIndex.from_product([dates, list("ABCDEF")], names=["begin", "secid"])
    p = pd.DataFrame(dict(close=100., vwap=100., value=1e6, ret=0., dividend=0., ruonia=0.), index=idx)
    p.loc[(dates[3], "F"), ["close", "vwap", "ret", "dividend"]] = [120., 120., .2, 1.]
    f = pd.DataFrame([range(6)] * len(dates), index=dates, columns=list("ABCDEF"), dtype=float)
    f.loc[dates[2]:] *= -1
    return p, f


@pytest.mark.parametrize("sat,sun", [(False, False), (False, True), (True, False), (True, True)])
def test_weekend_config_drives_mask_and_local_prompt(monkeypatch, sat, sun):
    from local_mutation import messages
    from run_config import apply_environment
    for key in ("ALPHA_TRADE_SATURDAY", "ALPHA_TRADE_SUNDAY", "ALPHA_SUNDAY_METRICS"):
        monkeypatch.delenv(key, raising=False)
    dates = pd.date_range("2023-01-05 21:00", periods=4, freq="D", tz="UTC")  # Moscow Fri..Mon
    assert trading_mask(dates).tolist() == [True, False, False, True]
    apply_environment({"calendar": {"trade_saturday": sat, "trade_sunday": sun}})
    assert trading_mask(dates).tolist() == [True, sat, sun, True]
    assert metric_mask(dates).all()
    prompt = messages("brief", {"id": "a", "fitness": 0}, "", "f2_ic", "b1")
    assert f"trade_saturday={int(sat)}, trade_sunday={int(sun)}" in prompt[0]["content"]


def test_sunday_masks_use_moscow_time_and_reserved_exit(monkeypatch):
    monkeypatch.setenv("ALPHA_TRADE_SUNDAY", "false")
    dates = pd.to_datetime(["2023-01-07 22:00Z", "2023-01-08 22:00Z"])
    assert trading_mask(dates).tolist() == [False, True]
    dates = pd.date_range("2023-01-06", periods=5)
    assert block_exits([True, True, True, False, False], dates).tolist() == [True, False, False, False, False]
    monkeypatch.setenv("ALPHA_SUNDAY_METRICS", "false")
    assert metric_mask(dates).tolist() == [True, True, False, True, True]


def test_b1_no_sunday_trades_preserves_full_pnl_and_filters_sharpe(monkeypatch):
    from factor_portfolio import topk_sim as b1
    from foundation.scoring import sharpe_from_returns
    monkeypatch.setenv("ALPHA_TRADE_SUNDAY", "false")
    monkeypatch.setenv("ALPHA_SUNDAY_METRICS", "true")
    p, f = sunday_panel()
    monkeypatch.setattr(b1, "apply_universe", lambda f, p: f)
    monkeypatch.setattr(b1, "position_cap", lambda p: p.close.unstack() * 0 + 1)
    a = b1.simulate_topk_dropout(f, p, k=1, n_drop=1, fee=.01)
    assert a["net"].loc["2023-01-08"] == pytest.approx(.2)
    monkeypatch.setenv("ALPHA_SUNDAY_METRICS", "false")
    b = b1.simulate_topk_dropout(f, p, k=1, n_drop=1, fee=.01)
    pd.testing.assert_series_equal(a["equity"], b["equity"])
    assert b["sharpe"] == sharpe_from_returns(b["net"].loc[b["net"].index.dayofweek != 6])
    assert a["net_pnl"] == b["net_pnl"] and a["max_drawdown"] == b["max_drawdown"]
    monkeypatch.setenv("ALPHA_TRADE_SUNDAY", "true")
    c = b1.simulate_topk_dropout(f, p, k=1, n_drop=1, fee=.01)
    assert c["net"].loc["2023-01-08"] < .2


def test_b2_and_finale_keep_positions_and_accrue_sunday(monkeypatch):
    from factor_portfolio import beta_neutral as b2
    from factor_portfolio.vwap_execution import simulate_vwap
    monkeypatch.setenv("ALPHA_TRADE_SUNDAY", "false")
    p, f = sunday_panel()
    monkeypatch.setattr(b2, "market_return", lambda p: pd.Series(0., index=f.index))
    monkeypatch.setattr(b2, "liquid_mask", lambda p: p.close.unstack().notna())
    monkeypatch.setattr(b2, "shrink_beta", lambda ret, m: ret * 0 + 1)
    a = b2.simulate_beta_neutral(f, p, top_k=2, fee=.01)
    assert a.net.loc["2023-01-08"] > 0
    assert (a.weights.loc["2023-01-07"] != 0).equals(a.weights.loc["2023-01-08"] != 0)
    st = strategy()
    st["costs"].update(fee=.001, borrow_rate_annual=.1)
    ledger = simulate_vwap(f, p, f.notna(), st)
    for key in ("orders", "trades"):
        assert not ledger[key].date.dt.dayofweek.isin([5, 6]).any()
    assert ledger["daily"].loc["2023-01-07":"2023-01-08", "tau"].eq(0).all()
    row = ledger["daily"].loc["2023-01-08"]
    assert row.commission == 0 and row.tau == 0
    assert row.price_pnl > 0 and row.dividend_cash > 0 and row.borrow > 0


def test_metric_filter_does_not_shift_forward_targets(monkeypatch):
    from foundation.eval_protocol import calendar_target
    from factor_research.ic_metrics import ic_series
    p, f = sunday_panel()
    monkeypatch.setenv("ALPHA_SUNDAY_METRICS", "false")
    monkeypatch.setenv("ALPHA_TRADE_SUNDAY", "false")
    target = calendar_target(f, 2)
    assert target.loc["2023-01-07"].isna().all()  # execution Sunday
    assert target.loc["2023-01-08"].isna().all()  # observation excluded
    assert target.loc["2023-01-06"].isna().all()  # execution Saturday
    monkeypatch.setenv("ALPHA_TRADE_SATURDAY", "true")
    np.testing.assert_array_equal(calendar_target(f, 2).loc["2023-01-06"], f.loc["2023-01-08"])
    assert not (ic_series(f, target).index.dayofweek == 6).any()


def test_tz_drops_expired_sunday_order_before_monday(monkeypatch):
    from factor_portfolio.tz_sim import build_tz_data, TZParams, TZPortfolioSim
    monkeypatch.setenv("ALPHA_TRADE_SUNDAY", "false")
    p, f = sunday_panel()
    p["shares_factor"] = 1.
    p["close"], p["dividend"] = 100., 0.
    # Saturday requests A; Sunday's new signal again prefers the already-held F.
    f.loc["2023-01-08":] = np.arange(6)
    sim = TZPortfolioSim(build_tz_data(p), capital=100.)
    daily = sim.run(0, len(f), TZParams(top_k=1, per_name_cap=1., commission=.01), f.to_numpy())
    assert daily.loc["2023-01-08":"2023-01-09", "traded_notional"].eq(0).all()
    assert sim.held_set == frozenset({(5, 1)})


def test_yaml_calendar_transport_cpu_and_help():
    from run_config import render
    rendered = render({"calendar": {"trade_sunday": False, "sunday_metrics": True},
                       "llm": {"transport": "alpha_runtime.server_transport:create_transport"},
                       "evolution": {"cpus": 1}})
    assert "TRADE_SUNDAY=0" in rendered and "SUNDAY_METRICS=1" in rendered and "CPUS=1" in rendered
    for bad in ("false", 2):
        with pytest.raises(SystemExit):
            render({"calendar": {"trade_sunday": bad}})
    help_text = subprocess.check_output(["bash", "scripts/run_alpha.sh", "--help"], text=True)
    for flag in ("--tmux", "--cpus", "--trade-sunday", "--sunday-metrics"):
        assert flag in help_text

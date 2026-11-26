"""Small numeric WF240/20: past-only tuning, one carried OOS account, no services."""
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime
import math

import numpy as np

from alpha_pairs_minute.frozen.src.pairs_minute.replay import PortfolioState, rollover_state
from .execution import run_day


def _calendar(days):
    dates = tuple(d.day for d in days)
    if not dates or dates != tuple(sorted(set(dates))):
        raise ValueError("unique chronological trading dates required")
    for day in dates:
        if not "20140101" <= day <= "20241231":
            raise ValueError("only 2014–2024 development dates allowed")
        datetime.strptime(day, "%Y%m%d")
    return dates


@dataclass
class Account:
    state: PortfolioState = field(default_factory=PortfolioState)
    previous_day: str | None = None
    previous_lots: tuple[int, int] | None = None
    peak: float = 0.0
    drawdown: float = 0.0
    terminated: bool = False
    execution_prices: tuple[float | None, float | None] | None = None
    close_requested: bool = False


def replay(days, strategy, params, config, *, actions=(), account=None, spread_bps=5,
           compiled=True, dividend_factor=0.87, diagnostic=False):
    """Shared IS/OOS money path. New account is flat; supplied account is copied.

    These two strategy examples and DayInputs are trusted host code/data. This
    function is not a sandbox or proof of arbitrary generated Python causality.
    """
    _calendar(days)
    book = Account() if account is None else replace(account)
    action_days = tuple(a.day for a in actions)
    if action_days != tuple(sorted(set(action_days))):
        raise ValueError("one ordered corporate-action row per effective date")
    if book.previous_day is not None and book.previous_day >= days[0].day:
        raise ValueError("continuation must follow the previous trading date")
    daily = []
    for day in days:
        before = book.state
        position_trace = []
        dividend_cash = 0.0
        lots = tuple(map(int, day.daily[4:6]))
        if book.terminated:
            if before.left_lots or before.right_lots:
                raise ValueError("loss-terminated account must be flat")
            marked, fees, terminated = before.cash, (0.0, 0.0), True
            book.peak = max(book.peak, marked)
            book.drawdown = max(book.drawdown, book.peak - marked)
        else:
            if book.previous_day is not None:
                ledger = tuple(a for a in actions if book.previous_day < a.day <= day.day)
                book.state = rollover_state(before, previous_day=book.previous_day,
                    execution_day=day.day, actions=ledger, previous_round_lots=book.previous_lots,
                    current_round_lots=lots, dividend_factor=dividend_factor)
            modes = strategy.apply(day,dict(params))
            risk = strategy.risk(day,dict(params),modes) if hasattr(strategy,'risk') else None
            if risk is None:
                result = run_day(day, modes, config, book.state,
                                 spread_bps=spread_bps, compiled=compiled, peak_before=book.peak,
                                 diagnostic=diagnostic)
            else:
                from .risk import FillBasis, run_day as risk_day
                basis = FillBasis(book.execution_prices,book.close_requested)
                if book.previous_day is not None:
                    basis.rollover(ledger,(book.state.left_lots,book.state.right_lots))
                result = risk_day(day,modes,config,book.state,
                    decide=risk,basis=basis,spread_bps=spread_bps,peak_before=book.peak,
                    diagnostic=diagnostic,compiled=compiled)
                book.execution_prices = tuple(basis.prices)
                book.close_requested = basis.close_requested
            if diagnostic:
                position_trace = [[int(row[0]), int(row[11]), int(row[12])] for row in result.trace]
            if not result.complete or result.final_marked_pl is None:
                raise ValueError("incomplete monetary day; never omit a date")
            marked, fees, terminated = result.final_marked_pl, result.commissions, result.terminated_by_loss
            # The frozen terminal settlement can finish a loss close without
            # taking its normal order-completed branch. Preserve that marker.
            if result.final_state.reentry == -1:
                if result.final_state.left_lots or result.final_state.right_lots:
                    raise ValueError("unfinished loss liquidation at day boundary; no ordinary carry")
                terminated = True
            if terminated and (result.final_state.left_lots or result.final_state.right_lots):
                raise ValueError("loss stop ended before liquidation")
            dividend_cash = book.state.cash - before.cash
            book.state = result.final_state
            book.peak = result.peak
            book.drawdown = max(book.drawdown, result.sampled_drawdown)
        book.terminated = terminated
        daily.append({"day": day.day, "marked_pl": marked, "cash": book.state.cash,
                      "positions": [book.state.left_lots, book.state.right_lots],
                      "target_mode": book.state.target_mode, "reentry": book.state.reentry,
                      "commissions": list(fees), "dividend_cash": dividend_cash,
                      "terminated_by_loss": terminated})
        if diagnostic:
            # Compact actual executed positions, not the strategy's intended modes.
            daily[-1]["positions_by_minute"] = position_trace or [[int(row[0]), 0, 0] for row in day.rows]
        book.previous_day, book.previous_lots = day.day, lots
    return {"account": book, "daily": daily, "final_marked_pl": daily[-1]["marked_pl"],
            "sampled_drawdown": book.drawdown, "peak": book.peak,
            "total_commissions": round(sum(sum(d["commissions"]) for d in daily), 2)}


def pnl_over_dd(result):
    return result["final_marked_pl"] / max(result["sampled_drawdown"], 0.009)


def tune_optuna(strategy, evaluate, *, trials=30, seed=42):
    """In-memory, serial TPE; only admissibility may prune, never money errors."""
    import optuna
    if type(trials) is not int or trials < 1:
        raise ValueError("positive trial count required")
    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(
        seed=seed, n_startup_trials=10, multivariate=True, group=False,
        n_ei_candidates=24, constant_liar=False))
    study.enqueue_trial(dict(strategy.defaults))
    rows, attempts, seen = [], [], {}

    def objective(trial):
        params = strategy.suggest(trial)
        if not strategy.admissible(params):
            attempts.append({"number": trial.number, "parameters": params, "status": "constraint"})
            raise optuna.TrialPruned("inadmissible parameters")
        key = tuple(params.items())
        try:
            hash(key)
        except TypeError:
            # Fitted coefficients/list parameters are legitimate Python state.
            # Skip memoization rather than introducing a serialization protocol.
            key = ("uncached_trial", trial.number)
        if key in seen:
            index, status = seen[key], "duplicate"
        else:
            try:
                row = evaluate(dict(params))
                if not math.isfinite(row["objective"]):
                    raise ValueError("nonfinite IS objective")
            except Exception as error:
                raise RuntimeError("IS monetary evaluator failed") from error
            index, status = len(rows), "evaluated"
            rows.append(row)
            seen[key] = index
        attempts.append({"number": trial.number, "parameters": params, "status": status, "trial_index": index})
        return rows[index]["objective"]

    study.optimize(objective, n_trials=trials, n_jobs=1, catch=())
    if not rows:
        raise ValueError("no complete admissible IS trial")
    best = max(range(len(rows)), key=lambda i: rows[i]["objective"])
    return {"trials": rows, "attempts": attempts, "selected_index": best,
            "selected_parameters": dict(rows[best]["parameters"]), "optuna_version": optuna.__version__,
            "seed": seed, "trial_budget": trials}


def run_walk_forward(days, strategy, config, *, actions=(), spread_bps=5, trials=30,
                     seed=42, compiled=True, objective=pnl_over_dd, tuner=tune_optuna,
                     strategy_factory=None, diagnostic=False):
    """240 past dates per fit, up to20 subsequent dates per OOS; never reset OOS at a refit."""
    dates = _calendar(days)
    if len(days) <= 240:
        raise ValueError("need 240 IS dates and at least one OOS date")
    book, daily, windows = Account(), [], []
    for start in range(240, len(days), 20):
        lo, stop = start - 240, min(start + 20, len(days))
        is_days = tuple(days[lo:start])  # evaluator closure has no OOS slice
        if strategy_factory is not None:
            strategy = strategy_factory(is_days)

        def evaluate(params):
            result = replay(is_days, strategy, params, config, actions=actions,
                            spread_bps=spread_bps, compiled=compiled)
            return {"parameters": dict(params), "objective": float(objective(result)),
                    "net_pnl_rub": result["final_marked_pl"], "sampled_dd_rub": result["sampled_drawdown"],
                    "fees_rub": result["total_commissions"], "peak": result["peak"],
                    "dividend_cash": sum(r["dividend_cash"] for r in result["daily"]),
                    "IS_marks": [r["marked_pl"] for r in result["daily"]],
                    "final_state": asdict(result["account"].state)}

        tuning = tuner(strategy, evaluate, trials=trials, seed=seed)
        before = asdict(book)
        result = replay(tuple(days[start:stop]), strategy, tuning["selected_parameters"], config,
                        actions=actions, account=book, spread_bps=spread_bps, compiled=compiled,
                        diagnostic=diagnostic)
        book = result["account"]
        daily.extend(result["daily"])
        windows.append({"IS_first": dates[lo], "IS_last": dates[start - 1],
                        "OOS_first": dates[start], "OOS_last": dates[stop - 1],
                        "IS_indices": [lo, start], "OOS_indices": [start, stop],
                        "account_before": before, "account_after": asdict(book), **tuning})
    return {"strategy": strategy.name, "windows": windows, "daily": daily,
            "account": book, "final_marked_pl": daily[-1]["marked_pl"],
            "sampled_drawdown": book.drawdown, "peak": book.peak,
            "total_commissions": round(sum(sum(d["commissions"]) for d in daily), 2)}

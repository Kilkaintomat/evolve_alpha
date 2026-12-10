"""Read recorded evidence only. Paths in a snapshot are relative to its archive."""

import gzip
import hashlib
import json
import math
from pathlib import Path
from statistics import mean, stdev

CUTOFF = "2026-07-31"
ROLES = {"train": "IS · поиск", "val": "VAL · отбор", "oos": "OOS"}
LABELS = {
    "b2_return_pct": "Доходность B2, % NAV",
    "b2_drawdown_pct": "Макс. просадка B2, % NAV",
    "pnl_rub": "P&L, ₽",
    "turnover_rub": "Оборот, ₽",
    "ulcer_index_pct": "Ulcer Index, % NAV",
    "martin_ratio": "Martin ratio",
    "return_pct": "Net, %",
    "annual_linear_pct": "Net/год, %",
    "sharpe_0": "Sharpe",
    "max_drawdown_cref_pct": "MDD, %",
    "stress_return_pct": "Стресс, %",
    "benchmark_pct": "{benchmark}, %",
    "cagr_nav_pct": "CAGR, %",
    "drawdown_depth_pct": "Глубина MDD, %",
    "rank_ic": "Rank IC",
    "fitness": "Fitness",
    "sortino_0": "Sortino",
    "pnl_per_turn_normalized_bps": "Net/оборот в долях NAV, б.п.",
    "pnl_per_turn_bps": "P&L/оборот, б.п.",
    "rank_icir": "Rank ICIR",
    "ic": "IC",
    "calmar_linear": "Calmar",
    "max_abs_weight_mean_pct": "Сред. макс. вес, %",
    "turnover_annual": "Оборот/год, ×",
    "annual_cost_drag_pp": "Издержки/год, п.п.",
}


def within(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f"Artifact outside input directory: {name}")
    return path


class Archive:
    def __init__(self, root):
        self.root = root
        self.hashes = {}
        self.evidence = {}

    def data(self, name):
        path = within(self.root, name)
        data = path.read_bytes()
        self.hashes[str(Path(name))] = hashlib.sha256(data).hexdigest()
        return data

    def json(self, name, default=None, *, record=False):
        if not within(self.root, name).is_file():
            return default
        data = self.data(name)
        value = json.loads(gzip.decompress(data) if str(name).endswith(".gz") else data)
        if record:
            self.evidence[str(name)] = value
        return value

    def yaml(self, name):
        if not within(self.root, name).is_file():
            return {}
        try:
            import yaml
        except ImportError as exc:
            raise ValueError(
                "Install PyYAML to read the recorded YAML configuration"
            ) from exc
        return yaml.safe_load(self.data(name)) or {}


def numeric(value):
    if value is None or value == "" or isinstance(value, bool):
        return None
    n = float(value)
    return n if math.isfinite(n) else None


def ratio(x, y):
    return x / y if x is not None and y else None


def metrics(rows, capital):
    """Fixed reference capital, daily cash P&L, no reinvestment."""
    if not capital or capital <= 0 or not rows:
        raise ValueError(
            "Cannot summarize an empty path or nonpositive reference capital"
        )
    dates = [r["date"] for r in rows]
    if dates != sorted(set(dates)) or dates[-1] > CUTOFF:
        raise ValueError(
            "Daily series requires unique ordered sessions through 2026-07-31"
        )
    pnl = [numeric(row["net_pnl_rub"]) for row in rows]
    if None in pnl:
        raise ValueError("Daily net P&L contains a missing or non-finite value")
    n = len(rows)
    returns = [x / capital for x in pnl]
    daily_mean = mean(returns)
    sd = stdev(returns) if n > 1 else None
    cum = peak = 0.0
    drawdown = low = 0.0
    quarters = {}
    for day, ret in zip(dates, returns):
        cum += ret
        peak = max(peak, cum)
        drawdown = min(drawdown, cum - peak)
        low = min(low, cum)
        quarter = (day[:4], (int(day[5:7]) - 1) // 3)
        quarters[quarter] = quarters.get(quarter, 0.0) + ret
    turnover = [numeric(r.get("turnover_rub")) for r in rows]
    volume = sum(turnover) if None not in turnover else None
    weights = [numeric(r.get("max_abs_weight")) for r in rows]
    result = dict(
        pnl_rub=math.fsum(pnl),
        return_pct=100 * cum,
        annual_linear_pct=25200 * daily_mean,
        volatility_pct=100 * math.sqrt(252) * sd if sd is not None else None,
        sharpe_0=ratio(math.sqrt(252) * daily_mean, sd),
        sortino_0=ratio(
            math.sqrt(252) * daily_mean,
            math.sqrt(mean(min(x, 0) ** 2 for x in returns)),
        ),
        max_drawdown_cref_pct=100 * drawdown,
        calmar_linear=ratio(252 * daily_mean, -drawdown),
        positive_days_pct=100 * sum(x > 0 for x in returns) / n,
        quarters=len(quarters),
        positive_quarters=sum(x > 0 for x in quarters.values()),
        turnover_rub=volume,
        turnover_annual=ratio(volume, capital * n / 252),
        pnl_per_turn_bps=ratio(10000 * sum(pnl), volume),
        max_abs_weight_mean_pct=100 * mean(weights) if None not in weights else None,
    )
    try:
        result["cagr_nav_pct"] = (
            100 * math.expm1(math.log1p(cum) * 252 / n) if low > -1 else None
        )
    except OverflowError:
        result["cagr_nav_pct"] = None
    bench = [numeric(r.get("benchmark_pnl_rub")) for r in rows]
    if None not in bench:
        result["benchmark_pct"] = 100 * math.fsum(bench) / capital
    return result


def window(role, values=None, period="—", sessions=None, **extra):
    return dict(
        role=role,
        label=ROLES.get(
            role,
            {
                "val_oos": "VAL + OOS",
                "train_val_oos": "IS + VAL + OOS",
                "train_val": "IS + VAL",
            }.get(role, role),
        ),
        period=period,
        sessions=sessions,
        metrics=values or {},
        status="available" if values else "unavailable",
        **extra,
    )


def base(project, name, archive):
    return dict(
        schema_version="evolution-report/1",
        project=project,
        run_id=name,
        basis="fixed_reference_capital",
        benchmark="RUONIA",
        windows=[],
        selection={},
        entity={},
        protocol={},
        source={"sha256": archive.hashes},
        source_evidence=archive.evidence,
        unavailable={},
        epochs=[],
        human_figures=[],
        calculation={
            "annualization": 252,
            "ddof": 1,
            "risk_free": "zero",
            "drawdown": "negative percent of reference capital, reset peak per window",
        },
    )

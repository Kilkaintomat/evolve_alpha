"""Call the harness's own Paris reporter in an isolated process (no strategy import)."""

import json
import math
import sys
from pathlib import Path


def main():
    import pandas as pd

    sys.path.insert(
        0, str(Path(__file__).resolve().parents[3] / "backtests/paris-alpha/reference")
    )
    from backtest_functions import performance_reporter as reporter

    frame = pd.read_csv(sys.argv[1])
    metrics = {}
    if "signals_changed" in frame:
        metrics.update(reporter.calculate_strategy_trade_metrics(frame))
    cols = [
        k
        for k in ("portfolio_value", "imoex_value", "ruonia_value", "ruonia_1_baseline")
        if k in frame
    ]
    if cols:
        for year, row in reporter.calculate_calendar_year_returns(
            frame, cols
        ).iterrows():
            metrics.update({f"calendar_return.{year}.{k}": v for k, v in row.items()})
    for col in frame:
        if col.endswith(
            (
                "_cumulative_realized_pnl",
                "_cumulative_commission",
                "_cumulative_net_pnl",
                "_total_pair_pnl",
                "_cumulative_total_pnl",
            )
        ):
            metrics[col] = frame[col].iloc[-1]
    print(
        json.dumps(
            {
                k: float(v) if math.isfinite(float(v)) else None
                for k, v in metrics.items()
            }
        )
    )


if __name__ == "__main__":
    main()

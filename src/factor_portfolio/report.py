"""Champion report: keep the existing portfolio metrics, adapted, computed at the end.

Reuses foundation.scoring (sharpe_from_returns, calmar_from_path) on the cross-sectional
long-short return series, exactly as the pairs pipeline did on its aggregate series. The
metric functions are domain-agnostic over a return series, so only the input changes.
Adds Deflated Sharpe and PBO for multiple-testing control.
"""
from __future__ import annotations

import pandas as pd

from foundation.scoring import calmar_from_path, sharpe_from_returns


def champion_report(ls_returns: pd.Series) -> dict[str, float]:
    """Portfolio metric card on the long-short return series.

    Sharpe and Calmar reuse foundation.scoring verbatim. The rest (MaxDD, CAGR, net PnL,
    alpha, beta to IMOEX, hit-rate, turnover, DSR, PBO) port from pair_research.metrics
    and the anti-overfit references in the proposal.
    """
    equity = (1.0 + ls_returns.fillna(0.0)).cumprod()
    report: dict[str, float] = {
        "sharpe": sharpe_from_returns(ls_returns.values),
        "calmar": calmar_from_path(equity.values),
    }
    # TODO: max_drawdown, cagr, net_pnl, alpha, beta_imoex (expect near 0), hit_rate,
    # turnover, deflated_sharpe, pbo. Port from foundation/pair_research helpers.
    return report

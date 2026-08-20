from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel components for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    op = panel['open'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # Calculate liquidity exhaustion proxy: relative price distance * relative volume
    # Normalizing turnover helps detect abnormal liquidity regimes effectively
    vwap = val / (vol + 1e-9)
    liq_exhaustion = (vwap / (adj_c + 1e-9)) * (turnover / (TS_MEAN(turnover, 60) + 1e-9))

    # Beta-residualization to isolate idiosyncratic returns (250-bar trailing window)
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret

    # Overnight gap signal: normalized by 20-bar volatility to reduce noise
    # This prevents small-cap lottery gaps from dominating the signal
    raw_gap = (op / SHIFT(c, 1)) - 1
    vol_adj_gap = raw_gap / (TS_STD(raw_gap, 20) + 1e-6)

    # Construct the signal: Combine idiosyncratic reversal with liquidity-scaled gaps
    # Negative weighting targets mean-reversion anomalies
    raw_signal = beta_neutral_ret - (vol_adj_gap * liq_exhaustion)

    # Apply significant smoothing (250 bars) to enforce long-term persistence
    # This drastically reduces signal churn to meet <10x turnover targets
    smoothed_signal = DECAYLINEAR(raw_signal, 250)

    # Final cross-sectional ranking ensures a stable and robust long-only book order
    return ZSCORE(smoothed_signal)
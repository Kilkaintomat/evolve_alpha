from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_STD, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # Compute idiosyncratic residual returns to isolate alpha from market beta
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # Microstructure: Overnight vs Intraday reversal
    # Overnight signal captures early-morning liquidity rebalancing
    overnight_gap = (o / SHIFT(c, 1)) - 1
    # Intraday signal captures price drift mean reversion
    intraday_ret = (c / o) - 1

    # Liquidity scaling: Amihud-based measure to penalize illiquid regimes
    # 60-bar median provides a stable, outlier-resistant liquidity proxy
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
    liquidity_scaler = 1.0 / (amihud + 1e-9)

    # Decay components independently to match their respective information horizons
    # Overnight gap signal is faster-decaying, residual trend is slower
    signal_overnight = DECAYLINEAR(-overnight_gap, 20)
    signal_intraday = DECAYLINEAR(-intraday_ret, 40)
    signal_residual = DECAYLINEAR(res_ret, 120)

    # Combine components with liquidity scaling to manage rank stability
    combined_raw = (signal_overnight + signal_intraday + signal_residual) * liquidity_scaler

    # Final cross-sectional ranking to enforce stability for the long-only book
    return ZSCORE(combined_raw)
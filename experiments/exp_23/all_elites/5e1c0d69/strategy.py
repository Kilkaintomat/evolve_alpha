from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, REGBETA, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant components
    close = panel['close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')  # Macro context as a column

    # 1. Volume-relative momentum: normalize volume by turnover to isolate price drift
    # Use relative change in close price adjusted by volume participation
    # This captures structural momentum while dampening liquidity-driven noise
    price_ret = close.pct_change(1)
    vol_norm = vol / turnover.rolling(20, min_periods=5).mean()
    signal_raw = price_ret * vol_norm

    # 2. Smooth signal to reduce turnover (addressing excessive churn from shorter windows)
    smoothed_signal = DECAYLINEAR(signal_raw, 60)

    # 3. Incorporate macro-conditioning: align signal bias with USDRUB trend
    # This introduces a rotation mechanism relative to market regime shifts
    usd_trend = usdrub.pct_change(20)
    macro_signal = smoothed_signal * (1 + usd_trend)

    # 4. Explicit beta-residualization: ensures idiosyncratic return focus (b2_net_pnl improvement)
    # Trailing 252 bars for a stable estimate of the market-neutral component
    beta = REGBETA(macro_signal, mkt, 252)
    alpha = macro_signal - beta * mkt

    # 5. Final cross-sectional ranking to standardize output
    # Using ZSCORE to maintain robustness across varying market volatilities
    return ZSCORE(alpha)
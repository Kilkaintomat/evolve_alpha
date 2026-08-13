from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, TS_CORR, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Macro Trend: USDRUB trend to capture currency-sensitive regime bias
    usdrub_trend = (usdrub / usdrub.shift(60) - 1.0).mean(axis=1)
    
    # 2. Overnight Gap Alpha: Distinguish information vs liquidity noise
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    rel_ovn_vol = vol.div(vol.rolling(20).mean() + 1e-9)
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 3. Residual Momentum with Lead-Lag interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    
    # Interaction: Momentum scaled by USDRUB trend to capture currency-linked regime regimes
    macro_mod = 1.0 + 0.5 * RANK(usdrub_trend)
    momentum = momentum.mul(macro_mod, axis=0)

    # 4. Microstructure: Normalized range to avoid gap noise
    # Use log-range to capture price expansion while normalizing by volume
    range_proxy = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = EMA(range_proxy, 5)
    abnormal_turnover = RANK(val / TS_MEAN(val, 252))

    # 5. Adaptive Volatility Modulator: Cross-sectional rank-based gate
    # Using rank-based volatility prevents saturation during market-wide stress
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_gate = 1.0 - RANK(parkinson.rolling(60).mean())

    # 6. Combined Signal Construction
    raw_signal = (RANK(momentum) * 0.5) - (0.2 * RANK(spread_proxy)) + (0.3 * gap_alpha) + (0.2 * abnormal_turnover)

    # 7. Adaptive smoothing: Reduced EMA for responsiveness
    return RANK(EMA(raw_signal * vol_gate, 5))
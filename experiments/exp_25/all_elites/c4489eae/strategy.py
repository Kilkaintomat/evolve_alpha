from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extracted for microstructure and macro-regime analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Normalized VWAP pressure (price deviation from vwap)
    # We divide by (c + 1e-9) for stability, then scale by turnover to favor liquid names
    price_pressure = (vwap - c) / (c + 1e-9)
    liq_adj_pressure = price_pressure * turnover

    # 2. Volatility Component: Simple EMA of turnover-adjusted volume shocks
    # This captures abnormal activity which often precedes price reversals
    abnormal_vol = vol / (TS_MEAN(vol, 60) + 1e-9)
    vol_weight = 1.0 / (1.0 + EMA(abnormal_vol, 20))

    # 3. Flow Component: Price-Volume trend correlation
    # Captures persistent divergence between market price returns and trading volume
    pv_trend = CORR(ret, vol, 20)

    # 4. Composite Construction: Combine pressure and flow with volatility dampening
    # Multiplicative weighting ensures that high-volatility regimes are appropriately dampened
    raw_signal = (ZSCORE(liq_adj_pressure) + ZSCORE(pv_trend)) * vol_weight

    # 5. Macro-Conditioning: Align signal with the 20-day trend of USDRUB
    # Captures macro-regime sensitivity to currency shocks in the Russian market
    macro_trend = np.sign(usdrub.diff(20))
    macro_aligned = raw_signal * macro_trend

    # 6. Smoothing: Faster 10-day decay to reduce lag and improve responsiveness
    # Shorter window addresses the high-autocorr issue seen in 60-day EMA variants
    smoothed = DECAYLINEAR(macro_aligned, 10)

    # 7. Final cross-sectional ranking ensures stationarity for the long-only book
    return ZSCORE(smoothed)
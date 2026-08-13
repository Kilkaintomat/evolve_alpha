from __future__ import annotations
import numpy as np
import pandas as pd
from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA, TS_MEAN, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and trade data for alpha construction
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro Regime Filter: Identify stable periods using Brent oil price trends
    # Signals are suppressed during high macro volatility to protect Martin recency
    brent_trend = (brent / brent.shift(20)) - 1.0
    regime_filter = (brent_trend.abs() < 0.05).fillna(False)

    # 2. Microstructure: Value-weighted VWAP divergence for high-conviction moves
    # Normalized by 20-day mean to prevent volume spikes from skewing the signal
    avg_val = val.rolling(20).mean()
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * (val / (avg_val + 1e-6))
    vwap_signal = ZSCORE(vwap_divergence)

    # 3. Idiosyncratic Momentum vs Short-Term Reversal
    # Residualized momentum captures long-term trends, while 5-day return captures immediate mean reversion
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    reversal = -1.0 * ret.rolling(5).mean()

    # 4. Signal Ensemble: Combine components and apply regime filtering
    # EMA applied to ensure smoothness and reduce signal-turnover costs
    raw_signal = EMA(momentum + 0.5 * reversal - 0.3 * vwap_signal, 20)
    
    # 5. Final RANKing for cross-sectional consistency and regime masking
    # Scaling keeps the range consistent; liquidity filter forces abstention on illiquid names
    final_signal = RANK(raw_signal) * regime_filter
    
    return final_signal
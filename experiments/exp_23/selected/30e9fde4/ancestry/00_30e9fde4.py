from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Overnight microstructure mean-reversion (gap alpha)
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = RANK(overnight_ret - intraday_ret)

    # 2. Institutional pressure: Price-VWAP imbalance
    # Captured as a fast-decaying microstructure shock to provide lead-time
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)

    # 3. Residual Momentum with path quality filtering
    # Penalize assets with high volatility relative to their Parkinson range (lottery-like behavior)
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    path_quality = TS_STD(resid_ret, 20) / (parkinson.rolling(20).mean() + 1e-9)
    momentum = DECAYLINEAR(resid_ret, 40) * RANK(1.0 / (1.0 + path_quality))

    # 4. Microstructure Liquidity Gate (Amihud non-linear)
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liquidity_gate = 1.0 / (1.0 + np.exp(8.0 * (amihud_rel - 1.0)))

    # 5. Combined Alpha Construction
    # Re-weighted to prioritize fast microstructure cues (Gap, Imbalance) over slow trend
    raw_signal = (0.4 * gap_alpha - 0.3 * RANK(price_imb) + 0.3 * RANK(momentum)) * liquidity_gate

    # 6. Regime gate: Volatility persistence filter
    vol_proxy = DECAYLINEAR(parkinson**2, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 7. Final cross-sectional ranking with smoothing to reduce turnover
    # EMA window (8) strikes a balance between response and stability
    return RANK(EMA(raw_signal * regime_gate, 8))
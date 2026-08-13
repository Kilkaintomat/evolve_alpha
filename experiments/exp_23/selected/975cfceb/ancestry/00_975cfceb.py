from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD, TS_MAX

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

    # 3. Residual Momentum with path quality and distance-to-high filtering
    # Dampen overextended trends using distance-to-high contrarian filter
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    path_quality = TS_STD(resid_ret, 20) / (parkinson.rolling(20).mean() + 1e-9)
    dist_to_high = close / (TS_MAX(high, 252) + 1e-9)
    momentum = DECAYLINEAR(resid_ret, 40) * RANK(1.0 / (1.0 + path_quality)) * RANK(1.0 - dist_to_high)

    # 4. Microstructure Liquidity Gate (Amihud non-linear)
    # Softened gate slope from 8.0 to 4.0 for more stable coverage
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liquidity_gate = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0)))

    # 5. Combined Alpha Construction
    # Re-weighted to balance microstructure cues and dampened momentum
    raw_signal = (0.4 * gap_alpha - 0.3 * RANK(price_imb) + 0.3 * RANK(momentum)) * liquidity_gate

    # 6. Regime gate: Volatility persistence filter
    # Using rolling percentile (RANK) for stability across turbulence levels
    vol_proxy = DECAYLINEAR(parkinson**2, 60)
    regime_gate = 1.0 / (1.0 + RANK(vol_proxy).clip(0, None))

    # 7. Final cross-sectional ranking with increased smoothing (EMA 16)
    # Window increased to 16 to reduce turnover and align with information horizon
    return RANK(EMA(raw_signal * regime_gate, 16))
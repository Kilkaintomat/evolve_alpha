from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, REGBETA, EMA, RANK, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Microstructure: VWAP-close divergence (mean-reversion pressure)
    # Use EMA to smooth divergence and reduce high-frequency noise
    vwap_divergence = EMA((close / (vwap + 1e-6)) - 1.0, 20)

    # 2. Amihud Illiquidity: capture liquidity risk premium (absolute return / daily ruble turnover)
    # Use 20-day mean of absolute return relative to turnover to estimate impact cost sensitivity
    amihud = TS_MEAN(np.abs(ret) / (val + 1e-6), 20)
    
    # 3. Residual Momentum: Isolate idiosyncratic skill using 60-day beta
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 4. Liquidity Filter: Relaxed to 0.3 quantile to increase coverage and reduce churn
    liq_filter = (turnover > turnover.rolling(60).quantile(0.3)).astype(float)
    
    # 5. Integrated Alpha Construction: Combine signals
    # Combine momentum with microstructure and illiquidity premiums
    # Use negative vwap_divergence as a reversal signal
    raw_signal = (momentum - vwap_divergence - (RANK(amihud) * 0.5)) * liq_filter

    # 6. Scaling: Decay-weighted volatility scaling to favor stable regimes
    # Use 80-day decay to provide a smoother scaling factor compared to fixed windows
    vol_scale = DECAYLINEAR(TS_MEAN(np.abs(ret), 20), 80)
    scaled_signal = raw_signal / (vol_scale + 1e-6)

    # 7. Final cross-sectional normalization using ZSCORE for stable ranking
    return ZSCORE(scaled_signal)
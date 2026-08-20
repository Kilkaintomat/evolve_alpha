from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Microstructure Alpha: VWAP divergence weighted by institutional conviction proxy (volume rank)
    vwap_div = (close / (vwap + 1e-6) - 1.0) * RANK(val)

    # 2. Amihud Shock: Difference between short-term and trend liquidity to capture microstructure pressure
    amihud = (ret.abs() / (val + 1e-6))
    amihud_short = amihud.rolling(5).median()
    amihud_long = amihud.rolling(60).median()
    # High shock means liquidity is drying up relative to trend, often a precursor to reversal
    amihud_shock = amihud_short / (amihud_long + 1e-6)

    # 3. Regime-aware Volatility Proxy: Parkinson range standard deviation for scaling
    parkinson = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
    # Use a rolling mean of volatility to normalize signals during stress periods
    vol_regime = TS_MEAN(parkinson, 40)

    # 4. Residual Trend Component: Shortened momentum decay to improve recency-weighted IC
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 90)

    # 5. Composite Signal Construction: Balance momentum with liquidity microstructure
    # Subtracting the divergence/shock allows for contrarian mean-reversion in microstructure space
    raw_signal = momentum - 0.3 * vwap_div - 0.2 * amihud_shock
    
    # 6. Scaling: Normalize by vol_regime and apply liquidity dampening
    scaled_signal = raw_signal / (np.sqrt(vol_regime) + 1e-6)
    
    # 7. Sigmoid Liquidity Filter: Smoother cross-sectional participation
    # Using rank-based sigmoid to prioritize liquid names without binary cutoffs
    liq_score = RANK(val.rolling(60).median())
    final_signal = scaled_signal * (1.0 / (1.0 + np.exp(-10 * (liq_score - 0.5))))

    # Final cross-sectional normalization ensures the long-only book weights remain stable
    return ZSCORE(final_signal)
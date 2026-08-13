from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Normalized overnight gap signal
    # Log-return captures information diffusion; ZSCORE standardizes across the cross-section
    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Parkinson range provides a more robust vol proxy for trend quality
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Liquidity Friction: Abnormal volume growth to detect institutional flow
    # Capturing liquidity-driven dispersion rather than simple momentum
    abnormal_vol = vol / (vol.rolling(20).mean() + 1e-9)
    vol_momentum = RANK(abnormal_vol) * RANK(ret.rolling(20).mean())
    
    # 4. Adaptive Regime Filter: Market volatility-normalized conditioning
    # Tanh provides a smooth transition to dampen signal in high-vol regimes
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(3.0 * mkt_ret.rolling(60).mean() / mkt_vol)

    # 5. Signal Synthesis: Weighted combination
    # Using 120/240 decay to balance responsiveness and turnover costs
    raw_signal = (0.3 * trend_consistency + 0.4 * vol_momentum + 0.3 * overnight_gap)
    smoothed_signal = (0.6 * DECAYLINEAR(raw_signal, 120) + 0.4 * DECAYLINEAR(raw_signal, 240)) * regime_mask
    
    # 6. Non-linear Volatility adjustment: Final tail-risk management
    # Use SIGNEDPOWER to aggressively penalize high-volatility, unstable names
    std_adj = ret.rolling(60, min_periods=20).std() + 1e-9
    final_signal = smoothed_signal / SIGNEDPOWER(std_adj, 1.5)
    
    # Return cross-sectional rank for long-only book participation
    return RANK(final_signal)
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core pricing and metadata for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure: Normalized overnight gap signal
    # Captures drift between close and open to extract microstructure profit
    overnight_gap = RANK(np.log((o / (c_prev + 1e-9)).clip(0.95, 1.05)))

    # 2. Trend Quality: Parkinson-vol-normalized consistency
    # Measures how well price moves align with range-based volatility structure
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Liquidity Anomaly: EMA-weighted abnormal turnover
    # Prioritizes recent liquidity shocks using EMA to capture institutional flow
    ema_turn = turnover.ewm(span=20, adjust=False).mean()
    abnormal_turnover = RANK(turnover / (ema_turn + 1e-9))

    # 4. Regime Mask: Smoother market volatility normalization
    # Uses EMA for volatility to prevent signal flipping during high-vol regimes
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.ewm(span=120, adjust=False).mean() / mkt_vol)

    # 5. Signal Synthesis: Combining components with longer decay
    # Lengthening decay (720-day) suppresses high-frequency noise and reduces turnover
    raw_signal = (0.3 * DECAYLINEAR(overnight_gap, 720) + 
                  0.4 * DECAYLINEAR(trend_consistency, 720) + 
                  0.3 * abnormal_turnover) * regime_mask
    
    # 6. Final Risk Adjustment: Parkinson dampener penalizes intraday tails
    dampener = 1.0 / (1.0 + RANK(parkinson.rolling(60).mean()))
    final_signal = raw_signal * dampener
    
    # Return cross-sectional rank for stable long-only book participation
    return RANK(final_signal)
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, TS_CORR, SCALE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional calculation
    close = panel['close'].unstack('secid')
    close_lag = close.shift(1)
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Microstructure Signal: VWAP pressure (Close / VWAP - 1)
    vwap_pressure = SCALE((close / (vwap + 1e-9)) - 1.0)

    # 2. Overnight Gap: Capture discontinuous information diffusion
    gap = (open_px / close_lag) - 1.0
    vol_rel = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_signal = SCALE(gap * vol_rel)

    # 3. Lead-Lag Alpha: Correlate asset returns with lagged market returns
    # Captures response delay to IMOEX shocks; 20-day window is adaptive
    lead_lag = SCALE(TS_CORR(ret, mkt_ret.shift(1), 20))

    # 4. Normalized Parkinson Volatility: Intraday range volatility proxy
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean()
    vol_dampener = 1.0 - RANK(parkinson.pow(0.5))

    # 5. Liquidity conditioning: normalize by rolling average turnover
    adv_window = TS_MEAN(vol, 120)
    liq_norm = turnover / (adv_window + 1e-6)

    # 6. Signal Synthesis: Combine pressure, gap, and lead-lag components
    # Using SCALE() ensures individual alpha components contribute independently
    raw_signal = (vwap_pressure + (0.5 * gap_signal) + (0.4 * lead_lag)) * liq_norm * vol_dampener

    # 7. Apply decay: Reduced to 12 to maximize responsiveness to fresh information
    decayed_signal = DECAYLINEAR(raw_signal, 12)

    # 8. Final Ranking: ZSCORE and RANK to ensure cross-sectional neutrality
    # Necessary for stable projection onto the beta-orthogonal plane
    return ZSCORE(RANK(decayed_signal))
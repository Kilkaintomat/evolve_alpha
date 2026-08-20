from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX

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

    # 1. Volume-weighted price acceleration (VWAP divergence)
    # Detects institutional accumulation/distribution patterns
    vwap_div = (close / (vwap + 1e-9)) - 1.0
    rel_vol = val / val.rolling(20).median().fillna(method='ffill')
    accel_signal = ZSCORE(vwap_div * rel_vol)

    # 2. Overnight Gap decomposition
    # Capture mean-reversion in liquidity-validated gaps
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 3. Microstructure Cost Estimation (Corwin-Schultz)
    # Higher spreads often proxy for liquidity premium in illiquid names
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 4. Volatility regime gate (Relative to current cross-section)
    # Uses percentile rank to normalize volatility impact across the universe
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
    vol_proxy = DECAYLINEAR(parkinson, 20)
    regime_gate = RANK(vol_proxy) 

    # 5. Combined Signal with volume-price interaction
    # Weight components to favor stable microstructure signals over momentum-like reliance
    raw_signal = accel_signal - 0.3 * RANK(spread_proxy) + 0.2 * gap_alpha

    # 6. Final smoothing (21-day window)
    # Increased window to 21 to reduce factor_autocorr_raw and stabilize turnover
    return RANK(DECAYLINEAR(raw_signal * (1.0 - regime_gate), 21))
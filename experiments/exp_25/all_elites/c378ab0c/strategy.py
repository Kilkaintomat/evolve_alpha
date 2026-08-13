from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, SHIFT, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume for microstructure calculations
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Parkinson range volatility smoothed to reduce noise
    parkinson_vol = (np.log(h / (l + 1e-9)) ** 2) / (4 * np.log(2))
    vol_smooth = EMA(parkinson_vol, 60)

    # 2. Liquidity: Amihud proxy, smoothed to capture persistent friction
    amihud_proxy = abs(ret) / (turnover + 1e-9)
    liq_smooth = EMA(amihud_proxy, 60)

    # 3. Microstructure signal: Liquidity/Volatility ratio represents risk premium
    micro_signal = liq_smooth / (vol_smooth + 1e-9)

    # 4. Overnight Gap Reversal: Capitalize on gap-opening mean reversion
    # Higher gaps relative to previous prices often face mean reversion
    gap_signal = (prev_c - o) / (prev_c + 1e-9)

    # 5. Combine: Microstructure signal + Gap signal
    # Additive combination captures both intraday friction and overnight imbalances
    combined_alpha = micro_signal + gap_signal

    # 6. Macro-regime conditioning: 126-bar EMA trend of market returns
    # More responsive than 252-bar static window to capture structural regime changes
    mkt_trend = EMA(mkt_ret, 126)
    macro_adjusted_signal = combined_alpha * np.sign(mkt_trend)

    # 7. Final ZSCORE ensures cross-sectional robustness and normalization
    return ZSCORE(macro_adjusted_signal)
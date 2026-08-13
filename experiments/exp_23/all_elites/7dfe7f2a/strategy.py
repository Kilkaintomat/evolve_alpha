from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz Spread proxy
    # Using rolling log high/low to capture structural liquidity friction
    spread = np.log(high / (low + 1e-6))
    liq_spread = spread.rolling(20).mean()

    # 2. Structural Liquidity: Amihud measure
    # Capturing price impact sensitivity better than volume shocks alone
    amihud = abs(ret) / (val + 1e-6)
    amihud_liq = amihud.rolling(20).median()

    # 3. Microstructure: VWAP-Close divergence
    # Divergence indicates institutional execution pressure
    vwap_div = (close / (vwap + 1e-6)) - 1.0

    # 4. Overnight information: Gap returns
    # Exploiting price adjustment to overnight news
    gap = (open_p / (close.shift(1) + 1e-6)) - 1.0

    # 5. Macro Modulation: FX regime filter
    # Use a binary sign condition to define trend-following or mean-reversion focus
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    fx_regime = np.where(fx_trend > 0, 1.0, -1.0)

    # 6. Composite Alpha
    # Integrate signals with weightings that emphasize stable microstructure
    # Incorporate amihud_liq as a penalty for illiquidity
    raw_signal = (0.3 * (-ZSCORE(vwap_div)) + 0.3 * (-ZSCORE(gap)) + 0.4 * (-ZSCORE(amihud_liq))) * fx_regime

    # 7. Stabilization: Increased EMA window to 40
    # This reduces signal churn and improves the rank autocorrelation
    stabilized_signal = EMA(raw_signal, 40)

    # 8. Final Rank
    # ZSCORE/RANK combination standardizes the cross-section
    return RANK(ZSCORE(stabilized_signal))
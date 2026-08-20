from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGN, DELTA, WMA_CN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Smoothed USDRUB regime weight (252d trend)
    # Captures broader macro-cycles to bias the momentum signal without introducing high-freq churn
    usd_regime = EMA(DELTA(np.log(usdrub), 252), 60)

    # 2. Dual-Horizon Volatility Dampener: Combining 20d (reactive) and 252d (structural)
    # Prevents signal saturation in volatile regimes by scaling conviction based on stability
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 20) + EMA(park, 252)) + 1.0)

    # 3. Structural Momentum: Rank-based beta-neutral trend
    # Using a 252d lookback for residual returns to favor longer-term trend persistence
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 4. Liquidity-Momentum Filter: Price-Volume Correlation (20d)
    # Captures institutional accumulation/distribution patterns to refine trend signals
    pv_corr = CORR(ret, v, 20)
    
    # 5. Composite Signal Construction: Weighted for stability and alpha source diversity
    # Combining trend and conviction (PV correlation) scaled by the vol_dampener
    raw_signal = (0.6 * trend + 0.4 * RANK(pv_corr)) * vol_dampener * SIGN(usd_regime)

    # 6. Final Smoothing: WMA_CN(60) to reduce high-frequency rank jitter
    # Higher smoothing window actively targets the 57.0 annual turnover issue found in lineage
    smoothed_signal = WMA_CN(raw_signal, 60)

    # Final cross-sectional ranking ensures alpha remains book-neutral and stable
    return RANK(smoothed_signal)
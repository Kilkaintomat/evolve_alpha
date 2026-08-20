from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Residual Momentum: Idiosyncratic component
    beta = REGBETA(ret, mkt, 252)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 2. Lead-lag: Capture idiosyncratic diffusion (Increased weight per lineage)
    lead_lag = resid_ret * mkt.shift(1)

    # 3. Price-Volume Conviction: Correlation between volume and price change
    # Detects institutional accumulation/distribution patterns
    conviction = TS_CORR(val, ret, 20)

    # 4. Volatility Normalization: Parkinson range with stability cap
    park = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
    vol_short = park.rolling(20).mean()
    vol_long = park.rolling(120).mean()
    vol_ratio = vol_short / (vol_long + 1e-6)
    vol_ratio = np.minimum(vol_ratio, 5.0)  # Floor check to prevent extreme dispersion

    # 5. Macro-Regime Filter: FX volatility scaling
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(120).std()
    regime_adj = 1.0 / (fx_vol + 1e-4)

    # 6. Composite Alpha Construction
    # Momentum (0.5), Lead-lag (0.3), Conviction (0.2)
    raw_signal = (0.5 * momentum + 0.3 * lead_lag + 0.2 * conviction) * regime_adj
    
    # 7. Final alpha scaling
    scaled_signal = raw_signal / (vol_ratio + 0.1)

    return ZSCORE(scaled_signal)
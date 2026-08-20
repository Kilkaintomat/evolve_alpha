from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data with a 60-day window target for liquidity and vol
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence (institutional drift proxy)
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Path Quality: 60-day Parkinson range volatility proxy to reduce noise
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = RANK(parkinson.rolling(60).mean())
    
    # 3. Residual Momentum: Idiosyncratic component with sustained 120-day decay
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = EMA(resid_ret, 120)

    # 4. Lead-lag: Capture cross-sectional diffusion using lagged market interaction
    # This term exploits the tendency of stocks to lag the market index
    lead_lag = resid_ret.rolling(5).corr(mkt.shift(1))

    # 5. Macro-Regime Filter: 60-day FX volatility normalization
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 6. Amihud-style illiquidity: 60-day window for stability
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
    liq_adj = RANK(-amihud)

    # 7. Integration: Combine momentum, divergence, and lead-lag mechanism
    # Scaling via liquidity and volatility to control turnover and noise
    raw_signal = (momentum - 0.2 * vwap_divergence + 0.1 * lead_lag) * regime_adj
    
    # Final signal normalization
    scaled_signal = (raw_signal * liq_adj) / (vol_proxy + 1e-6)
    
    return ZSCORE(scaled_signal)
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro Regime Adjustment: Scaled logarithmic inverse volatility to protect alpha
    # Log transform stabilizes denominator against extreme shocks
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (np.log1p(fx_vol + oil_vol) + 1e-4)

    # 2. Institutional Flow: VWAP divergence with direct Amihud-style liquidity impact
    # Using rank-based liquidity penalty to ensure cross-sectional consistency
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    amihud = ret.abs() / (val + 1e-6)
    liq_penalty = RANK(-amihud.rolling(60).median())
    vwap_signal = vwap_div * liq_penalty

    # 3. Hybrid Momentum: Idiosyncratic component with adaptive decay
    # Combining 120-day structural trend with 20-day reversal to reduce style crowding
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    mom_long = DECAYLINEAR(resid_ret, 120)
    rev_short = -DECAYLINEAR(resid_ret, 20)
    momentum = 0.7 * mom_long + 0.3 * rev_short

    # 4. Volatility Normalization: Parkinson range reflects intraday dispersion
    park = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
    vol_proxy = EMA(park, 60)

    # 5. Composite Alpha Construction
    # Combined signal with momentum and liquidity-aware microstructure pressure
    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)

    # 6. Cross-sectional ranking
    # RANK ensures stability for the long-only book, neutralizing outliers
    return RANK(scaled_signal)
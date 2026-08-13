from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Institutional Flow: VWAP divergence with rank-based liquidity penalty
    # Using rank-based transformation to prevent extreme value outliers from dominating cross-section
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    amihud = ret.abs() / (val + 1e-6)
    liq_penalty = RANK(-amihud.rolling(60).median())
    vwap_signal = ZSCORE(vwap_div * liq_penalty)

    # 2. Residual Momentum: Idiosyncratic component with adaptive decay
    # 120-day trend captures structural persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 3. Regime Conditioning: Volatility-of-volatility (Parkinson range dispersion)
    # Signals perform poorly during high-dispersion regimes; use Parkinson range to gate exposure
    park = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
    vol_proxy = EMA(park, 60)
    
    # Market regime filter: gate signal strength by market volatility trend
    mkt_vol = EMA(mkt.abs(), 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(mkt_vol))

    # 4. Composite Alpha Construction
    # Momentum backbone adjusted for microstructure pressure and volatility regime
    raw_signal = (momentum - 0.2 * vwap_signal) * regime_gate
    
    # 5. Volatility Scaling and Final Rank normalization
    # Normalizing by rolling proxy to ensure cross-sectional stability
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
    
    # Final cross-sectional ranking ensures uniform book exposure and lower churn
    return RANK(scaled_signal)
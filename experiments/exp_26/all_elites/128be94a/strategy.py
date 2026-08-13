from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, SIGNEDPOWER, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic Alpha: Beta-neutral residual return
    # Stripping market beta identifies asset-specific signal momentum
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret
    momentum = residual_ret.rolling(20).mean()

    # 2. Microstructure Friction: Lead-lag capture
    # Captures frictions where asset returns catch up to market moves
    lead_lag = ret * mkt_ret.shift(1)

    # 3. Liquidity-Price Impact (Amihud-style)
    # Captures price sensitivity to volume, a proxy for institutional crowding
    price_impact = (ret.abs()) / (volume + 1e-9)

    # 4. Regime Filter: Long-term FX trend conditioning
    # 60-day lookback reduces whipsaw risk in FX-dependent regimes
    fx_trend = (usdrub / usdrub.shift(60)) - 1
    regime_weight = np.tanh(fx_trend * 10)

    # 5. Volatility Scaling: Parkinson range dampening
    # Parkinson range is a more robust vol proxy than simple std; dampening noise in tails
    parkinson = (high / (low + 1e-9)).apply(np.log).pow(2).rolling(20).mean().pow(0.5)
    vol_dampener = 1 / (1 + parkinson.rolling(20).std())

    # 6. Combined Alpha Synthesis
    # Integrating signals and applying cross-sectional ZSCORE to ensure signal quality
    raw_signal = (momentum + 0.3 * lead_lag - 0.2 * ZSCORE(price_impact)) * vol_dampener
    
    # 7. Apply Regime and Smoothing
    # Use wider EMA (60 days) to reduce turnover and align with macro persistence
    # Conditioned by the FX regime to ensure the strategy is active in favourable environments
    smoothed = EMA(raw_signal * regime_weight, span=60)

    # 8. Distributional Contrast
    # SIGNEDPOWER 1.2 provides contrast without extreme tail sensitivity
    return SIGNEDPOWER(smoothed, 1.2)
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Improved Liquidity-Adjusted Signal (Amihud-inspired)
    # Captures price impact per unit of turnover to signal institutional demand
    amihud = np.abs(ret) / (value + 1e-6)
    rel_vol = volume / TS_MEAN(volume, 60)
    liq_signal = -1.0 * (amihud * rel_vol)

    # 2. Residual Momentum: Isolate idiosyncratic component from market beta
    # Use 60-day window to remain responsive but keep signal stable
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 3. Seasonal Signal: Dividend Anticipation
    # Dividend yield provides a structural, low-frequency filter for quality names
    div_signal = RANK(div_yield)

    # 4. Integrate signals with longer decay to reduce turnover
    # Decaying over 180 bars forces the model to capture persistent trends
    raw_signal = DECAYLINEAR(resid_ret + 0.5 * liq_signal + 0.2 * div_signal, 180)

    # 5. Macro Regime Filter: Normalize by FX volatility to dampen signal noise
    # Using a 60-day window for robust FX risk assessment
    usdrub = panel['usdrub'].unstack('secid')
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).abs().rolling(60).mean()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 6. Final Signal Construction and Cross-Sectional Ranking
    # Ranking ensures that the tail signals are stable and relative across the universe
    final_signal = raw_signal * regime_adj
    
    return RANK(final_signal)
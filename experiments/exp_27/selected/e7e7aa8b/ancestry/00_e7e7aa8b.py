from __future__ import annotations
import pandas as pd
from helper import SCALE, ZSCORE, DECAYLINEAR, REGBETA, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and liquidity metrics
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Microstructure Alpha: VWAP deviation captures institutional price pressure
    # Deviation of close from VWAP provides a superior signal compared to simple up-day counts.
    vwap_dev = DECAYLINEAR(c / vw - 1, 20)

    # 2. Residualization: Isolate idiosyncratic momentum against the market index
    # Beta estimated on a 126-bar window for regime-relevant market neutrality.
    beta = REGBETA(ret, mkt, 126).shift(1)
    residual_alpha = vwap_dev - beta * mkt

    # 3. Macro Regime Filter: Condition signal based on directionality of FX shocks
    # Using SIGN() creates a robust switch to avoid regime-dependent signal noise.
    fx_trend = DECAYLINEAR(fx, 20)
    regime_signal = residual_alpha * SIGN(fx_trend)

    # 4. Final cross-sectional normalization
    # Use SCALE/ZSCORE to ensure the factor is cross-sectionally stable for the long-short book.
    return SCALE(ZSCORE(regime_signal))
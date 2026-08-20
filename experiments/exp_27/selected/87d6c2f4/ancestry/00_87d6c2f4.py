from __future__ import annotations
import pandas as pd
from helper import SCALE, ZSCORE, DECAYLINEAR, REGBETA, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume inputs
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    fx_ret = panel['usdrub'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure Alpha: VWAP deviation smoothed over 90 bars to reduce turnover
    # Captured as (Close/VWAP - 1). Using longer DECAYLINEAR to improve persistence and reduce churn.
    vwap_dev = DECAYLINEAR(c / vw - 1, 90)

    # 2. Residualization: Remove beta to isolate idiosyncratic momentum
    # Beta estimated on 250 bars, applied with 1-bar lag for robustness.
    beta = REGBETA(ret, mkt_ret, 250).shift(1)
    residual_alpha = vwap_dev - beta * mkt_ret

    # 3. Macro Regime Filter: Use SIGN to switch signal based on FX momentum
    # This filters noisy price pressure into a directional switch, amplifying when FX trend aligns.
    fx_trend = SIGN(DECAYLINEAR(fx_ret, 60))
    regime_signal = residual_alpha * fx_trend

    # 4. Liquidity Tilt: Adjust by relative turnover to favor names with lower market impact
    # This penalizes illiquid names in the ranking to avoid slippage.
    liq_tilt = turnover / turnover.rolling(20, min_periods=10).median()
    final_signal = regime_signal * liq_tilt

    # 5. Normalization: SCALE and ZSCORE ensure cross-sectional cross-comparison stability
    # Standardizing the factor output for the beta-neutral projection engine.
    return SCALE(ZSCORE(final_signal))
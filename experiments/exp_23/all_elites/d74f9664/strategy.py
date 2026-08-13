from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Residual Momentum: Idiosyncratic component with stabilized 120-bar decay
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    # Smoothed momentum reduces noise compared to short-term reversals
    momentum = DECAYLINEAR(resid_ret, 120)

    # 2. Microstructure: VWAP divergence to capture price-volume pressure
    # Using ZSCORE to normalize cross-sectionally
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = ZSCORE(vwap_div)

    # 3. Liquidity Mask: Filter out the bottom 20% of names by volume rank
    # This stabilizes the ranking by excluding illiquid securities prone to noise
    liq_rank = RANK(val.rolling(60).median())
    liq_mask = (liq_rank > 0.2).astype(float)

    # 4. Signal Fusion: Combined momentum and microstructure pressure
    # Combining to capture structural trends moderated by microstructure pressure
    raw_signal = (momentum - 0.2 * vwap_signal) * liq_mask

    # 5. Final Stabilization: EMA smoothing to dampen remaining signal turnover
    # EMA window of 10 provides a balance between responsiveness and turnover reduction
    final_signal = EMA(raw_signal, 10)

    # 6. Normalize cross-sectionally for stable ranking input
    return RANK(final_signal)
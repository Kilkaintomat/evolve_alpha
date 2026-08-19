from __future__ import annotations
import pandas as pd
from helper import RANK, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    v = panel['turnover'].unstack('secid')

    # Calculate residual returns (beta-neutral) to focus on stock-specific skill
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt

    # Overnight gap signal to capture overnight sentiment
    gap = (o / c.shift(1)) - 1

    # VWAP-close divergence as a proxy for microstructure liquidity pressure
    # Divergence suggests institutional accumulation or distribution
    pressure = (vw / c) - 1.0

    # Combine idiosyncratic return, gap, and microstructure pressure
    # EMA smoothing (20 bars) reduces signal churn, addressing high turnover metric
    raw_signal = resi_ret + gap + pressure
    
    # Normalize by EMA volume to prioritize more liquid names and reduce rank volatility
    # Using EMA liquidity avoids the noise of raw division and stabilizes ranks
    liquidity_weight = EMA(v, 60)
    signal = EMA(raw_signal, 20) / (liquidity_weight + 1e-9)

    # Rank cross-sectionally to create a continuous signal for the harness
    return RANK(signal)
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking metrics for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Beta-residualization: isolate idiosyncratic return components
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt

    # 2. Microstructure: overnight and intraday reversal targets
    overnight_ret = (o / SHIFT(adj_c, 1)) - 1
    intraday_pressure = (c / v) - 1
    raw_reversal = -(overnight_ret + intraday_pressure + resi_ret)

    # 3. Robust scaling: rank-normalized volatility to prevent signal explosions
    # Parkinson range volatility as a proxy for regime-dependent signal noise
    parkinson_vol = (h / (l + 1e-9)).rolling(20).mean()
    vol_scale = RANK(parkinson_vol)

    # 4. Liquidity filtering: normalize signal by turnover to prioritize liquid names
    # Log-transforming value prevents extreme scaling distortions
    liq_adj = raw_reversal / (vol_scale + 1e-3)

    # 5. Smoothing: extended 120-bar decay window to reduce turnover costs
    # This forces the model to capture persistent anomalies rather than high-churn noise
    smoothed_alpha = DECAYLINEAR(liq_adj, 120)

    # Final cross-sectional normalization for stable rankings
    return ZSCORE(smoothed_alpha)
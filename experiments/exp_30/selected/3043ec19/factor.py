from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary series and unstack to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    low = panel['low'].unstack('secid')
    high = panel['high'].unstack('secid')

    # 1. Beta-neutralize returns to focus on idiosyncratic stock-specific performance
    # Using 250-bar lag to ensure we are not using future information in beta estimation
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt

    # 2. Compute Amihud illiquidity proxy as a structural liquidity-risk factor
    # High values indicate lower liquidity/higher friction, which often command a premium
    # Adding small constant 1e-6 to avoid division by zero
    amihud = (ret.abs() / (val.replace(0, 1e-6))).rolling(60).mean()

    # 3. Overnight gap interaction with volatility filtering
    # Interaction term: gap * trailing volatility (range-based) to filter high-vol junk
    # This forces the signal to prioritize stable overnight price adjustments
    gap = (o / c.shift(1)) - 1
    vol_filter = (high / low).rolling(252).std()
    filtered_gap = gap / (vol_filter + 1e-6)

    # 4. Combine signals using EMA for persistence and turnover reduction
    # Combine idiosyncratic momentum, structural liquidity, and filtered sentiment
    # We use a 20-bar EMA to smooth the rank churn
    raw_signal = resi_ret + (0.5 * amihud) + (0.3 * filtered_gap)
    smoothed_signal = EMA(raw_signal, 20)

    # 5. Final RANK transformation
    # Rank ensures cross-sectional stability and neutralizes distributional extremes
    return RANK(smoothed_signal)
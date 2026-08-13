from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core price and volume data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid') # Aggregate market return for liquidity regime

    # 1. Trend Momentum: 40-day window for improved information horizon
    # Using volume-weighted baseline to filter for sustained institutional flow
    vol_smooth = EMA(vol, 40)
    trend = DECAYLINEAR(ret * (vol / (vol_smooth + 1e-9)), 40)

    # 2. Liquidity-Beta Component: Interaction of idiosyncratic and systematic liquidity shocks
    # Quantifies stock sensitivity to market-wide turnover fluctuations
    mkt_liq = turnover.mean(axis=1)
    liq_beta = TS_CORR(turnover, mkt_liq, 40)

    # 3. Non-linear Volatility Gate: Parkinson range to capture idiosyncratic risk
    # Power-gated (power=1.5) to modulate signal strength without full exclusion
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(40).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(1.5))

    # 4. Microstructure Filter: Close-to-VWAP divergence moderated by liquidity-beta
    # Captures mean-reversion anomalies adapted to current liquidity regime
    micro_reversion = (close / (vwap + 1e-9)) - 1.0
    micro_signal = micro_reversion * (1.0 + ZSCORE(liq_beta))

    # 5. Signal Synthesis: Additive combination with cross-sectional RANK to ensure stability
    # Balances momentum and microstructure while applying volatility dampening
    raw_signal = (0.6 * ZSCORE(trend) - 0.4 * ZSCORE(micro_signal)) * vol_gate

    # 6. Final Ranking for Beta-Neutral book execution
    # RANK ensures uniform cross-sectional distribution and stable execution
    return RANK(raw_signal)
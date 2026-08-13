from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, liquidity, and VWAP for microstructure analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Price-VWAP deviation captures institutional order flow pressure
    # Deviation from vwap is a classic micro-anomaly; normalize by price
    # Use a 60-bar EMA to drastically reduce signal noise/churn as per insight
    pressure = EMA((close - vwap) / close, 60)

    # 2. Add a trend component to improve decay horizon and signal persistence
    # 20-day return captures the momentum style edge
    trend = (close / SHIFT(close, 20)) - 1.0

    # 3. Liquidity conditioning with stable volume metric
    # Use 20-bar EMA of turnover as a conviction weight
    liq_conviction = EMA(turnover, 20)

    # 4. Integrate signals: Combine pressure and trend, weighted by liquidity
    # This hybrid approach balances fast micro-anomalies with longer-term trends
    combined_signal = (pressure + 0.5 * trend) * liq_conviction

    # 5. Cross-sectional normalization using RANK for improved stability
    # RANK prevents outliers from dominating the long-only book formation
    factor = RANK(combined_signal)

    return factor
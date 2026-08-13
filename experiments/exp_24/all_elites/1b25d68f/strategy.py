from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant data fields to wide format for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    # Calculate volume-weighted price deviation to capture institutional liquidity flow
    # Relative proximity of price to VWAP indicates potential price pressure
    price_pressure = (vwap - close) / close
    # Smooth the turnover (60-bar median used in universe definition) for relative scaling
    # Using a 20-bar mean to capture recent anomalies in volume vs normal liquidity
    smoothed_turnover = turnover.rolling(window=20).mean()
    # Construct the anomaly signal: high pressure on high turnover suggests institutional exit/entry
    # Normalizing by volume helps suppress noise in low-liquid names
    factor = price_pressure * smoothed_turnover
    # Final cross-sectional rank ensures stability across the 50-stock liquid universe
    return RANK(factor)
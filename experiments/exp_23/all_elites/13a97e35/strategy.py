from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, TS_CORR, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core signals
    h = panel['high'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Price-Volume Interaction: Correlation between price trend and volume
    # This captures the persistence of price moves associated with trading volume.
    price_trend = DECAYLINEAR(c, 10)
    pvol_corr = TS_CORR(price_trend, v, 20)
    
    # 2. Microstructure Signal: VWAP deviation captures intraday liquidity pressure
    # Close/VWAP - 1 indicates whether the current session finished above or below the average execution price.
    vwap_dev = (c / vwap) - 1
    
    # 3. Enhanced IMAX: Smoothing the high-recency signal to reduce turnover
    # DECAYLINEAR provides a higher weight to recent peaks, reducing noise from older spikes.
    signal_imax = DECAYLINEAR(h, 10)
    
    # 4. Integrate components into a continuous factor
    # We combine long-term correlation, price deviation, and recency of highs.
    # We use RANK to ensure consistency across the cross-section.
    combined = RANK(pvol_corr) + RANK(vwap_dev) + RANK(signal_imax)
    
    # 5. Final centering using ZSCORE to ensure the factor is robust across time and names.
    # Returning the ZSCORE of the final aggregated component.
    return ZSCORE(combined)
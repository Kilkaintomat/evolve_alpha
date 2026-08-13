from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, REGBETA, TS_CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume data extraction for microstructure analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure signal: Price deviation from VWAP
    # Indicates intraday execution pressure imbalances
    price_vwap_dev = (c / vwap) - 1.0
    
    # 2. Volume divergence: Correlation between returns and volume
    # Captures institutional buying/selling pressure trends (20-day window)
    vol_price_corr = TS_CORR(ret, vol, 20)
    
    # 3. Combine signals and scale by volatility to handle regime changes
    # Volatility normalization improves consistency in regimes with varying risks
    combined_signal = (price_vwap_dev + vol_price_corr) / (TS_STD(ret, 20) + 1e-6)
    
    # 4. Smooth the signal to reduce churn and increase stability
    # Extended window to 90 days to capture persistent inefficiencies and lower annual turnover
    smoothed_dev = DECAYLINEAR(combined_signal, 90)
    
    # 5. Beta-residualization to isolate idiosyncratic alpha
    # Removing systematic risk exposure improves long-short book performance
    beta = REGBETA(ret, mkt, 252)
    residual_alpha = smoothed_dev - (beta.shift(1) * mkt)
    
    # 6. Cross-sectional ranking
    # Ensures distribution stability across the 50-stock universe
    return RANK(residual_alpha)
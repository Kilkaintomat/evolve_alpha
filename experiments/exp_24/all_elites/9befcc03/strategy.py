from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD, EMA, RANK, REGBETA, CORR
from seed_pools.ops import SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure Signal: Price deviation from VWAP normalized by volatility
    # This captures short-term mean reversion and liquidity-driven price pressure
    price_pressure = (close - vwap) / (TS_STD(close, 20) + 1e-9)
    
    # 2. Volume Interplay: Capture conviction via price-volume correlation
    # Divergence between price and volume indicates exhaustion, creating a signal
    conviction = CORR(RANK(close), RANK(volume), 20)
    
    # 3. Composite Interaction: Combine pressure and conviction as a non-momentum alpha
    # Interaction term uses price-volume dynamics rather than pure price momentum
    raw_alpha = price_pressure * conviction
    
    # 4. Residualization: Force beta-neutrality against IMOEX to reduce crowding
    # Using REGBETA to strip away index-sensitive momentum components
    beta = REGBETA(raw_alpha, mkt_ret, 252)
    residual_alpha = raw_alpha - beta.shift(1) * mkt_ret
    
    # 5. Stability Layer: Apply EMA to align turnover with the 0.9 autocorrelation target
    # This smoothing reduces high-frequency noise and stabilizes the book turnover
    smoothed_factor = EMA(residual_alpha, 10)
    
    # Rank the signal cross-sectionally for robust portfolio construction
    return RANK(smoothed_factor)
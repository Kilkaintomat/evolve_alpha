from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, ZSCORE, SHIFT, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Use a shorter window for beta estimation (60 bars) to adapt to shifting regimes
    beta = REGBETA(ret, mkt, 60)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Microstructure pressure: volume-price divergence, capturing liquidity-sensitive price moves
    # Using volume-weighted average price difference normalized by price
    vwap_divergence = (close - vwap) / (close + 1e-9)
    
    # Compute a cross-sectionally stable signal by combining idiosyncratic return and microstructure pressure
    # Use RANK to keep the signal distribution consistent and reduce sensitivity to extreme returns
    alpha_raw = RANK(resi_ret) - RANK(vwap_divergence)
    
    # Apply EMA smoothing to balance information decay and turnover costs
    # The window is set to 40 to strike a balance between decay horizon and churn
    smoothed_signal = EMA(alpha_raw, 40)
    
    # Final cross-sectional ranking to ensure neutrality and stable book exposure
    return ZSCORE(smoothed_signal)
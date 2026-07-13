from __future__ import annotations

import pandas as pd
import numpy as np

from helper import EMA, RANK, ZSCORE, REGBETA, TS_RANK, TS_MEAN, SHIFT, SIGN, TS_STD, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw matrices
    vwap = panel["vwap"].unstack("secid")
    mkt_ret = panel["mkt_ret"].groupby(level="begin").first()
    volume = panel["volume"].unstack("secid")
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")
    high_price = panel["high"].unstack("secid")
    low_price = panel["low"].unstack("secid")
    
    # 2. Daily returns from VWAP
    vwap_ret = vwap.pct_change(fill_method=None).fillna(0.0)
    
    # 3. Calculate 252-day market beta and beta-residualized returns to isolate idiosyncratic moves
    beta = REGBETA(vwap_ret, mkt_ret, 252)
    beta_shifted = beta.shift(1)
    mkt_ret_copied = mkt_ret.to_frame().reindex(vwap_ret.index).iloc[:, 0]
    resid_ret = vwap_ret.sub(beta_shifted.mul(mkt_ret_copied, axis=0))
    
    # 4. Integrate Parkinson range volatility to proxy intraday noise/pressure
    raw_parkinson = LOG(high_price / low_price.where(low_price > 0))
    parkinson_rank = RANK(raw_parkinson)
    smoothed_parkinson = TS_MEAN(parkinson_rank, 21)
    
    # 5. Robust overnight gap formulation
    prior_close = SHIFT(close_price, 1)
    overnight_gap = open_price - prior_close
    smoothed_gap = TS_MEAN(overnight_gap, 21)
    gap_rank = RANK(smoothed_gap)
    
    # 6. Amihud-style illiquidity proxy: absolute idiosyncratic return per unit of volume
    # Add a cross-sectional volume rank to avoid extreme outlier volume scaling
    vol_rank = TS_RANK(volume, 120)
    abs_resid_ret = resid_ret.abs()
    # Avoid division by zero by adding a small positive constant to ranked volume
    raw_illiquidity = abs_resid_ret / (vol_rank + 0.01)
    
    # 7. Multi-horizon illiquidity and volatility interaction
    # We analyze liquidity-driven return pressure across multiple horizons
    blend = None
    horizons = (21, 42, 63, 126, 252)
    
    for lag in horizons:
        # Smooth dynamic illiquidity over the horizon
        mean_illiquidity = TS_MEAN(raw_illiquidity, lag)
        
        # Multiply by Parkinson volatility to capture high-volatility illiquid bottlenecks (liquidity premium)
        illiquidity_pressure = mean_illiquidity * smoothed_parkinson
        
        # Add overnight gap sentiment conditioning cross-sectionally
        conditioned_signal = RANK(illiquidity_pressure) + gap_rank
        
        # Standardize the horizon signals cross-sectionally using RANK
        sig_ranked = RANK(conditioned_signal)
        
        # Accumulate horizon signals
        blend = sig_ranked if blend is None else blend + sig_ranked
        
    # 8. Average across horizons
    avg_signal = blend / float(len(horizons))
    
    # 9. Smooth the final factor with a 45-day EMA to suppress high-frequency noise and maintain low turnover
    smoothed_factor = EMA(avg_signal, 45)
    
    # Return the final daily cross-sectional ranking
    return RANK(smoothed_factor)
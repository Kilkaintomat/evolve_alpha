from __future__ import annotations

import pandas as pd
import numpy as np

from helper import (
    EMA,
    RANK,
    REGBETA,
    SHIFT,
    TS_MEAN,
    TS_STD,
    TS_RANK,
    ZSCORE,
    LOG
)

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw price, volume, and market return series
    vwap = panel["vwap"].unstack("secid")
    mkt_ret = panel["mkt_ret"].groupby(level="begin").first()
    volume = panel["volume"].unstack("secid")
    high = panel["high"].unstack("secid")
    low = panel["low"].unstack("secid")
    
    # 2. Compute vwap returns and long-term beta to remove market portfolio exposure
    vwap_ret = vwap.pct_change(fill_method=None).fillna(0.0)
    beta = REGBETA(vwap_ret, mkt_ret, 180) # 180-day robust beta
    
    # 3. Calculate idiosyncratic residual returns and rebuild residual price path
    beta_shifted = beta.shift(1)
    mkt_ret_copied = mkt_ret.to_frame().reindex(vwap_ret.index).iloc[:, 0]
    resid_ret = vwap_ret.sub(beta_shifted.mul(mkt_ret_copied, axis=0))
    resid_price = resid_ret.cumsum()
    
    # 4. Parkinson range-volatility proxy (high-to-low log ratio) to evaluate range quality
    # We add a small offset to prevent log of zero on theoretical zero-range bars
    parkinson_vol = LOG(high / low.where(low > 0, 1e-5) + 1e-5)
    vol_rank = TS_RANK(volume, 120)
    parkinson_rank = TS_RANK(parkinson_vol, 120)
    
    # Combine range volatility and volume ranks to isolate high-liquidity active bars
    condition_weight = vol_rank * parkinson_rank
    
    # 5. Measure overnight gap direction to scale trend momentum based on overnight conviction
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")
    prior_close = SHIFT(close_price, 1)
    overnight_gap = (open_price / prior_close.where(prior_close > 0) - 1.0).fillna(0.0)
    gap_direction = TS_RANK(overnight_gap, 21) - 0.5 # 21-day centered gap indicator
    
    blend = None
    horizons = (60, 90, 120, 180)
    
    # 6. Accumulate normalized multi-horizon trend deviations
    for lag in horizons:
        resid_ma = TS_MEAN(resid_price, lag)
        raw_dev = resid_price - resid_ma
        
        # Normalize raw trend deviation by its rolling volatility to prevent scaling distortion
        dev_vol = TS_STD(raw_dev, lag)
        scaled_dev = raw_dev / dev_vol.where(dev_vol > 0, 1.0)
        
        # Multiply scaled trend deviation by the liquidity-volatility condition and gap direction
        conditioned_signal = scaled_dev * condition_weight * gap_direction
        
        # Use cross-sectional rank normalization to suppress extreme outlier effects
        sig_ranked = RANK(conditioned_signal) - 0.5
        
        blend = sig_ranked if blend is None else blend + sig_ranked
        
    # Average cross-sectional signal across all horizons
    avg_signal = blend / float(len(horizons))
    
    # 7. Smooth with a slow 70-day EMA to guarantee low turnover and minimal execution drag
    smoothed_factor = EMA(avg_signal, 70)
    
    # 8. Return final cross-sectional rank
    return RANK(smoothed_factor)
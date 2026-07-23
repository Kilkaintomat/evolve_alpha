from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, REGBETA, SIGN, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw data fields
    px = panel["adj_close"].unstack("secid")             # Adjusted closes
    ret = panel["ret"].unstack("secid")                 # Daily returns
    vol = panel["volume"].unstack("secid")               # Daily volume
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # IMOEX returns
    
    # 2. Compute market-neutral residual returns (using 126-bar fast-adapting beta)
    beta = REGBETA(ret, mkt, 126)                                # Rolling beta
    resid_ret = ret.sub(beta.shift(1).mul(mkt, axis=0))          # Residual returns
    
    # 3. Create Residual OBV (accumulate volume signed by residual return direction)
    # We use stable cumulative sum of signed residual returns multiplied by volume
    resid_sign = SIGN(resid_ret)
    vol_filled = vol.fillna(0.0)
    resid_obv = (resid_sign * vol_filled).cumsum()
    
    # 4. Extract OBV trend (long-term slope)
    # Normalise slope over 63 bars by the rolling average volume to maintain scale independence
    avg_vol = TS_MEAN(vol_filled, 126)
    obv_slope = (resid_obv - resid_obv.shift(40)) / (40.0 * avg_vol.clip(lower=1e-5))
    
    # 5. Smooth the final factor via EMA to drastically reduce turnover
    smoothed_factor = EMA(obv_slope, 40)
    
    # 6. Return cross-sectional rank
    return RANK(smoothed_factor)
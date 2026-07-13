from __future__ import annotations

import pandas as pd

from helper import EMA, RANK, REGBETA, TS_RANK, TS_MEAN, SHIFT, SIGN, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices, volumes, and market index returns
    vwap = panel["vwap"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    open_p = panel["open"].unstack("secid")
    close_p = panel["close"].unstack("secid")
    mkt_ret = panel["mkt_ret"].groupby(level="begin").first()
    
    # 1. Overnight gap logic to capture persistent sentiment regimes
    # We measure if the market opens higher than the previous day's close
    prev_close = SHIFT(close_p, 1)
    overnight_gap = open_p / prev_close.where(prev_close > 0) - 1.0
    # Smooth overnight gap over a 21-day window to capture stable regimes
    gap_regime = TS_MEAN(SIGN(overnight_gap), 21)
    # Rank-standardize the gap regime to make interactions robust across names
    ranked_gap_regime = RANK(gap_regime)

    # 2. Daily Beta-Residualized returns
    # Use daily changes in VWAP for the residualization
    vwap_ret = vwap.pct_change(fill_method=None).fillna(0.0)
    # Estimate a 250-bar rolling beta to the market
    beta = REGBETA(vwap_ret, mkt_ret, 250)
    # Subtract market beta to isolate idiosyncratic pricing
    beta_shifted = beta.shift(1)
    mkt_ret_copied = mkt_ret.to_frame().reindex(vwap_ret.index).iloc[:, 0]
    resid_ret = vwap_ret.sub(beta_shifted.mul(mkt_ret_copied, axis=0))
    
    # 3. Robust, smoothed volume conditioning
    # Normalize volume using a rolling rank over 120 days to capture relative liquidity surges
    vol_rank_120 = TS_RANK(volume, 120)
    
    blend = None
    # Multi-horizon robust trend horizons matching the slow execution requirements
    horizons = (60, 90, 120, 180, 250)
    
    # 4. Calculate residual trend agreement combined with volume and overnight gap filters
    for lag in horizons:
        # Instead of cumprod drift, we accumulate daily residual returns over the trailing horizon
        # This acts as a robust market-neutral trend baseline
        resid_path = TS_SUM(resid_ret, lag)
        resid_ma = TS_MEAN(resid_path, lag)
        trend_dev = resid_path - resid_ma
        
        # Standardize trend deviation to cross-sectional rank before interaction
        ranked_trend_dev = RANK(trend_dev)
        
        # Condition trend deviations using both the standardized volume rank and ranked overnight regimes
        conditioned_signal = ranked_trend_dev * vol_rank_120 * ranked_gap_regime
        
        # Cross-sectional rank of the conditioned signal
        sig_rank = RANK(conditioned_signal)
        
        # Aggregate across horizons
        blend = sig_rank if blend is None else blend + sig_rank
        
    # Average rank across all horizons
    avg_rank = blend / float(len(horizons))
    
    # Smooth the final blended factor with a 20-day EMA to suppress high-frequency noise while improving freshness
    smoothed_factor = EMA(avg_rank, 20)
    
    # Return final cross-sectional rank
    return RANK(smoothed_factor)
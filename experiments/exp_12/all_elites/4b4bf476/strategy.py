from __future__ import annotations

import pandas as pd

from helper import EMA, RANK, REGBETA, TS_RANK, TS_MEAN, TS_STD, SHIFT, SIGN, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract price, volume, high, low matrices from the panel
    vwap = panel["vwap"].unstack("secid")
    mkt_ret = panel["mkt_ret"].groupby(level="begin").first()
    volume = panel["volume"].unstack("secid")
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")
    high = panel["high"].unstack("secid")
    low = panel["low"].unstack("secid")
    
    # 2. Compute VWAP daily returns
    vwap_ret = vwap.pct_change(fill_method=None).fillna(0.0)
    
    # 3. Estimate long-term market beta over 250 bars to isolate idiosyncratic returns
    beta = REGBETA(vwap_ret, mkt_ret, 250)
    beta_shifted = beta.shift(1)
    mkt_ret_copied = mkt_ret.to_frame().reindex(vwap_ret.index).iloc[:, 0]
    resid_ret = vwap_ret.sub(beta_shifted.mul(mkt_ret_copied, axis=0))
    
    # 4. Homoscedastic scaling of residual returns to prevent high-vol periods/stocks from dominating
    resid_ret_std = TS_STD(resid_ret, 60)
    # Volatility-adjusted residual returns
    resid_ret_scaled = resid_ret / resid_ret_std.where(resid_ret_std > 0)
    
    # 5. Reconstruct cumulative residual price path from scaled residual returns
    resid_price = resid_ret_scaled.cumsum()
    
    # 6. Normalize volume using 120-day TS_RANK to identify robust institutional activity
    vol_rank_120 = TS_RANK(volume, 120)
    
    # 7. Compute overnight gap as percentage return to avoid nominal price scaling issues
    prior_close = SHIFT(close_price, 1)
    overnight_gap_pct = (open_price - prior_close) / prior_close.where(prior_close > 0)
    
    # 8. Smooth overnight gap direction over 21 days to capture medium-term liquidity shifts
    smoothed_gap = TS_MEAN(overnight_gap_pct, 21)
    gap_direction = SIGN(smoothed_gap)
    
    # 9. Compute Parkinson range volatility to proxy trend path quality (lower volatility indicates smoother trend)
    # Parkinson formula: ln(H/L)^2 / (4 * ln(2))
    hl_log = LOG(high / low.where(low > 0))
    parkinson = TS_MEAN(hl_log * hl_log, 20)
    parkinson_rank = TS_RANK(parkinson, 120)
    # Smoother trends (lower Parkinson rank) are preferred to filter out noisy/choppy regimes
    path_quality = 1.0 - parkinson_rank
    
    blend = None
    horizons = (60, 90, 120, 180, 250)
    
    # 10. Blend residual trend deviations across multiple horizons
    for lag in horizons:
        # Calculate deviation of residual price from its rolling mean
        resid_ma = TS_MEAN(resid_price, lag)
        trend_dev = resid_price - resid_ma
        
        # Condition the trend signal with volume surge, overnight gap direction, and path quality
        conditioned_signal = trend_dev * vol_rank_120 * gap_direction * path_quality
        
        # Use cross-sectional RANK instead of ZSCORE inside the loop to ensure robust rank aggregation
        sig_rank = RANK(conditioned_signal)
        
        # Accumulate across horizons
        blend = sig_rank if blend is None else blend + sig_rank
        
    # Average the ranks across the 5 horizons
    avg_signal = blend / float(len(horizons))
    
    # 11. Apply 50-day EMA smoothing to reduce final signal turnover while preserving responsiveness
    smoothed_factor = EMA(avg_signal, 50)
    
    # 12. Return the final cross-sectional ranking
    return RANK(smoothed_factor)
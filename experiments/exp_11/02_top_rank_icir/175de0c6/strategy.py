from __future__ import annotations

import pandas as pd

from helper import RANK, ZSCORE, TS_MEAN, TS_MAX, TS_STD, EMA, REGBETA, DELTA, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract stock daily returns, turnover ratios, and market benchmark returns
    # Using turnover (volume / shares outstanding) standardizes liquidity spikes across different market-caps
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # 2. Extract macro series: USD/RUB exchange rate and Brent crude prices
    usdrub = panel["usdrub"].unstack("secid").mean(axis=1)
    brent = panel["brent"].unstack("secid").mean(axis=1)
    
    # 3. Estimate rolling beta to the market index over a quarterly (63-bar) window
    # Shifting by 1 bar prevents contemporaneous look-ahead leakage
    mkt_beta = REGBETA(ret, mkt_ret, 63)
    res_ret = ret - mkt_beta.shift(1) * mkt_ret
    
    # 4. Standardize residual returns by rolling standard deviation to avoid scale drift
    rolling_vol = TS_STD(res_ret, 63) + 1e-5
    norm_res_ret = res_ret / rolling_vol
    
    # 5. Construct asset-specific normalized price paths with compounding product
    # Clipping prevents extreme single-day return anomalies from permanently distorting the history
    res_px = (1.0 + norm_res_ret.fillna(0.0).clip(-0.1, 0.1)).cumprod()
    
    # 6. Compute proximity to the 252-day (1-year) residual price peak
    rolling_max = TS_MAX(res_px, 252)
    proximity = res_px / (rolling_max + 1e-5)
    
    # 7. Formulate a Turnover Surge factor normalized against quarterly turnover levels
    turnover_surge = turnover / (TS_MEAN(turnover, 63) + 1e-5)
    
    # 8. Extract smoothed short-term changes in macro variables using 10-day EMAs
    usd_change = DELTA(EMA(usdrub, 10), 5)
    brent_change = DELTA(EMA(brent, 10), 5)
    
    # 9. Define longer-term macro regime trends (63-day horizon)
    usd_trend = EMA(usd_change, 63)
    brent_trend = EMA(brent_change, 63)
    
    # 10. Calculate asset-specific sensitivities to the USD exchange rate
    usd_beta = REGBETA(res_ret, usd_change, 126)
    
    # 11. Construct the petroruble conditioning macro variable
    macro_regime = ZSCORE(usd_trend) - ZSCORE(brent_trend)
    
    # 12. Scale the USD sensitivities of individual assets by the macro regime
    macro_alignment = usd_beta.mul(macro_regime, axis=0)
    
    # 13. Apply individual linear decay filters to the raw components before compiling
    # This mitigates smoothing leakage and preserves cross-sectional contrast during combination
    smooth_breakout = DECAYLINEAR(ZSCORE(proximity * turnover_surge), 65)
    smooth_macro = DECAYLINEAR(ZSCORE(macro_alignment), 65)
    
    # 14. Combine the pre-smoothed structural breakout and macro alignment via simple addition
    joint_factor = smooth_breakout + smooth_macro
    
    # 15. Return the final cross-sectional ranking
    return RANK(joint_factor)
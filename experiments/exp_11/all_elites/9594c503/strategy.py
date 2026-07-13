from __future__ import annotations

import pandas as pd

from helper import RANK, ZSCORE, TS_MEAN, TS_MAX, TS_STD, EMA, REGBETA, DELTA, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Unstack essential price and volume components
    close = panel["close"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")
    open_px = panel["open"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # 2. Extract macro parameters
    usdrub = panel["usdrub"].unstack("secid").mean(axis=1)
    brent = panel["brent"].unstack("secid").mean(axis=1)
    
    # 3. Decompose overnight gap returns and intraday returns
    # Shifting the close to avoid look-ahead, capturing pure overnight gaps
    prev_close = adj_close.shift(1)
    overnight_ret = (open_px / prev_close - 1.0).fillna(0.0)
    intraday_ret = (adj_close / open_px - 1.0).fillna(0.0)
    
    # 4. Compute rolling beta-residualized returns for cleaner idiosyncratic paths
    mkt_beta = REGBETA(ret, mkt_ret, 63)
    res_ret = ret - mkt_beta.shift(1) * mkt_ret
    rolling_vol = TS_STD(res_ret, 63) + 1e-5
    norm_res_ret = res_ret / rolling_vol
    
    # 5. Build cumulative path of idiosyncratic return dynamics
    res_px = (1.0 + norm_res_ret.fillna(0.0).clip(-0.1, 0.1)).cumprod()
    rolling_max = TS_MAX(res_px, 252)
    proximity = res_px / (rolling_max + 1e-5)
    
    # 6. Amihud-like proxy: daily return magnitude divided by standardized turnover
    # This captures the price-impact of trading volume
    turnover_smooth = TS_MEAN(turnover, 90) + 1e-5
    amihud_proxy = abs(intraday_ret) / (turnover_smooth)
    amihud_smooth = EMA(amihud_proxy, 63)
    
    # 7. Formulate quiet accumulation vs. high-impact breakout signal
    breakout_signal = proximity * amihud_smooth
    
    # 8. Filter and smooth macro trends with a slow horizon to control turnover
    usd_change = DELTA(EMA(usdrub, 15), 5)
    brent_change = DELTA(EMA(brent, 15), 5)
    usd_trend = EMA(usd_change, 90)
    brent_trend = EMA(brent_change, 90)
    
    # 9. Compute asset sensitivity to the exchange rate
    usd_beta = REGBETA(res_ret, usd_change, 126)
    
    # 10. Construct the macro conditioning regime variable
    macro_regime = ZSCORE(usd_trend) - ZSCORE(brent_trend)
    macro_alignment = usd_beta.mul(macro_regime, axis=0)
    
    # 11. Apply slow decay filters to prevent rapid rank reshuffling
    smooth_breakout = DECAYLINEAR(ZSCORE(breakout_signal), 90)
    smooth_macro = DECAYLINEAR(ZSCORE(macro_alignment), 90)
    
    # 12. Combine features and produce the final cross-sectional ranking
    joint_factor = smooth_breakout + smooth_macro
    return RANK(joint_factor)
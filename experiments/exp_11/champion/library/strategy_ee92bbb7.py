from __future__ import annotations

import pandas as pd

from helper import EMA, RANK, REGBETA, TS_MEAN, TS_STD, ZSCORE, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract core price, market, and macro fields
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    
    # 2. Estimate market beta with a robust 75-bar rolling window to isolate idiosyncratic returns
    beta = REGBETA(ret, mkt_ret, 75)
    
    # 3. Compute beta-residualized stock returns to isolate idiosyncratic returns
    # Shifting beta by 1 step prevents look-ahead information leakage
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 4. Construct the cumulative trajectory of residual stock prices
    res_price = res_ret.cumsum()
    
    # 5. Measure residual medium-term trend quality (6-month momentum excluding the most recent month)
    mom_res = res_price.shift(21) - res_price.shift(126)
    
    # 6. Extract macro drivers (USDRUB exchange rate and Brent crude price) cleanly across names
    usdrub = panel["usdrub"].unstack("secid").mean(axis=1)
    brent = panel["brent"].unstack("secid").mean(axis=1)
    
    # 7. Compute smooth, stationary macro changes over a 10-bar EMA and 5-bar delta
    usd_smooth = EMA(usdrub, 10)
    brent_smooth = EMA(brent, 10)
    usd_change = usd_smooth - usd_smooth.shift(5)
    brent_change = brent_smooth - brent_smooth.shift(5)
    
    # 8. Standardize macro changes over a rolling 126-bar window to prevent historical drift
    usd_clean = (usd_change - TS_MEAN(usd_change, 126)) / (TS_STD(usd_change, 126) + 1e-8)
    brent_clean = (brent_change - TS_MEAN(brent_change, 126)) / (TS_STD(brent_change, 126) + 1e-8)
    
    # 9. Formulate the petroruble regime: positive when USD rises (ruble falls) and Brent falls
    # This characterizes a macro environment where commodity exporters face specific currency-revenue dynamics
    macro_regime = usd_clean - brent_clean
    
    # 10. Estimate individual stock sensitivity (beta) to the USD change using a 126-bar window
    usd_beta = REGBETA(res_ret, usd_change, 126)
    
    # 11. Combine stock-level USD beta with the macro regime to dynamically tilt exposures
    # We multiply the stock's currency sensitivity by the prevailing macro environment
    macro_tilt = usd_beta.mul(macro_regime, axis=0)
    
    # 12. Blend the idiosyncratic price trend with the macro-tilted factor
    # This creates a dual-alpha mechanism: trend-following backed by macro-fundamental alignment
    blended_factor = RANK(mom_res) + RANK(macro_tilt)
    
    # 13. Apply a slow 45-day EMA followed by a secondary rank to suppress noise and minimize turnover
    smoothed_ranks = EMA(RANK(blended_factor), 45)
    
    return RANK(smoothed_ranks)
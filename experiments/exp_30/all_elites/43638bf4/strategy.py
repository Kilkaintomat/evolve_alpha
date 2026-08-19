from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_MEAN, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary market and stock data
    adj_c = panel['adj_close'].unstack('secid')
    op = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turn = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Beta-neutral idiosyncratic return
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Idiosyncratic Reversal (Relative strength indicator)
    # Using rolling 60-bar quantile-like decay to capture mean reversion
    idiosyncratic_reversal = -beta_neutral_ret.rolling(60).mean()
    
    # 3. Liquidity exhaustion detection
    # Abnormal liquidity: current turnover relative to 60-bar mean
    norm_turnover = turn / (TS_MEAN(turn, 60) + 1e-9)
    
    # 4. Macro-regime adjustment
    # USDRUB trend influence on sign of alpha
    macro_bias = SIGN(DELTA(usdrub, 20))
    
    # 5. Combine and scale
    # Reversal signal scaled by abnormal turnover to penalize illiquid regimes
    raw_signal = idiosyncratic_reversal * macro_bias / (norm_turnover + 1e-9)
    
    # 6. Smooth to enforce low churn
    # 200-bar decay ensures stable, persistent signals with low turnover costs
    smoothed_signal = DECAYLINEAR(raw_signal, 200)
    
    # 7. Final cross-sectional ranking
    return ZSCORE(smoothed_signal)
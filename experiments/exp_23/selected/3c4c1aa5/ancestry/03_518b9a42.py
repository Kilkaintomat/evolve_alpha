from __future__ import annotations
import pandas as pd
from helper import REGBETA, TS_MEAN, RANK, ZSCORE, SCALE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core series to wide format (begin x secid)
    # adj_close for returns, volume/value for liquidity, mkt_ret for beta
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Calculate trailing 60-day ADV to normalize liquidity
    adv60 = TS_MEAN(val, 60)
    
    # Compute rolling beta to market (IMOEX) to isolate idiosyncratic components
    # We use a 252-day window to maintain stable structural risk estimates
    beta = REGBETA(ret, mkt, 252)
    
    # Create residual return: return - beta * mkt_ret
    # Using shift(1) for the beta coefficient to ensure no look-ahead
    residual_ret = ret - beta.shift(1) * mkt
    
    # Calculate a cross-sectional liquidity score: relative turnover ratio
    # This normalizes by universe-wide liquidity to identify stocks with abnormal volume
    liq_score = SCALE(val / adv60)
    
    # Combine the residual momentum (residual returns over 60 days) with the liquidity score
    # We use a weighted rank structure to favor persistent performance in stable liquidity
    # This mechanism avoids the high churn of purely intraday signal calculation
    momentum_score = RANK(residual_ret.rolling(60).mean())
    
    # Final factor is the Z-scored interaction of momentum and liquidity
    # ZSCORE forces the factor to be cross-sectionally centered at zero
    final_factor = ZSCORE(momentum_score * liq_score)
    
    return final_factor
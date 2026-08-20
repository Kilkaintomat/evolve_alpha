from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and market context
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid') # Needed for macro conditioning
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Using 252d EMA for persistent, stable signals
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 252))

    # 2. Dynamic Volatility: Parkinson range stability
    # Normalized over 252d to dampen regime-based volatility spikes
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 252) + 1e-9)

    # 3. Macro-Conditioned Residual Trend
    # Consolidated momentum to 252d, multiplied by USDRUB trend for regime-sensitivity
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    momentum = EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9)
    macro_bias = np.sign(usdrub / usdrub.shift(252) - 1.0)
    trend = RANK(momentum * macro_bias)

    # 4. Liquidity-Beta interaction
    # Captures liquidity risk premium sensitive to market return correlation
    liq_beta = RANK(CORR(ret, mkt_ret, 60) * turnover)

    # 5. Composite Signal construction
    # Prioritize trend and liquidity-beta, penalizing microstructure friction
    raw_signal = (0.5 * trend + 0.3 * liq_beta - 0.2 * cs_spread)
    
    # Volatility normalization to maintain consistent signal distribution
    final_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)

    # Return final rank
    return RANK(final_signal)
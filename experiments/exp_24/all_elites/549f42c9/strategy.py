from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, REGBETA, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = panel['adj_close'].unstack('secid').shift(1)
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for transaction cost inefficiency
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60, min_periods=30).mean()

    # 2. Liquidity penalty: Amihud ratio to penalize high-slippage assets
    amihud = abs(ret) / (val + 1e-6)

    # 3. Liquidity dynamics: Volume shock to identify momentum vs reversal
    vol_avg = vol.rolling(60, min_periods=30).mean() + 1e-9
    vol_surprise = vol / vol_avg

    # 4. Overnight Alpha: Log gap return to capture overnight risk premium
    gap = np.log(o / (prev_c + 1e-9))

    # 5. Path Quality: Distance to 252-day high for momentum filtering
    dist_high = (c / (TS_MAX(c, 252) + 1e-9)) - 1.0

    # 6. Regime Filter: Softened tanh slope (5) for nuanced participation
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.tanh(5 * (mkt_ema_fast - mkt_ema_slow))

    # 7. Raw Signal Assembly: Balanced microstructure and flow signals
    raw_signal = -0.3 * RANK(cs_spread) + 0.2 * RANK(gap) + 0.1 * dist_high - 0.2 * RANK(amihud) + 0.2 * RANK(vol_surprise)
    beta = REGBETA(raw_signal, mkt_ret, 60)
    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)
    
    # 8. Modulated Signal: Linear interaction avoids noise magnification
    final_signal = alpha_signal * regime_filter

    # 9. Smoothing: DecayLinear(20) balances responsiveness and stability
    final_alpha = DECAYLINEAR(final_signal, 20)

    # Return final cross-sectional rank
    return RANK(final_alpha)
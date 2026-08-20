from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Gap Alpha: Normalized to prevent outlier dominance and scaled by turnover
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Intraday Momentum Exhaustion: Range ratio modulation
    range_ratio = ZSCORE((high - low) / (np.abs(close - open_p) + 1e-9))

    # 3. Corwin-Schultz style microstructure friction proxy
    # Uses daily high/low to infer price discovery dynamics and liquidity costs
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 4. Residual Momentum: Idiosyncratic component extraction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 5. Amihud Liquidity Gate: Tightened sensitivity to filter illiquid noise
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = EMA(amihud / amihud.rolling(60).mean().fillna(method='ffill'), 10)
    liq_gate = 1.0 / (1.0 + np.exp(12.0 * (amihud_rel - 1.0))) # Increased sensitivity to 12.0

    # 6. Combined Signal with volatility-weighted integration
    raw_signal = (RANK(momentum) * liq_gate) - 0.25 * RANK(spread_proxy) + 0.15 * gap_alpha - 0.1 * range_ratio

    # 7. Regime adjustment using Parkinson volatility
    # Damping during volatile regimes to ensure drawdown consistency
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    turnover_weight = RANK(val.rolling(20).mean())
    z_reg = ZSCORE(vol_proxy * turnover_weight).clip(0, None)
    regime_gate = 1.0 / (1.0 + (z_reg ** 1.5)) # Smoother damping function than raw clipping

    # 8. Final smoothing: Window 10 balances signal decay and turnover costs
    return RANK(EMA(raw_signal * regime_gate, 10))
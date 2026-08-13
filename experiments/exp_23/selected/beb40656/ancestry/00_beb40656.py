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
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Gap Alpha captures overnight vs intraday information diffusion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Flow Alpha: Abnormal volume and VWAP-divergence
    # Captured via price-vwap imbalance times relative volume
    rel_vol = val / val.rolling(20).mean()
    price_imb = (close / (vwap + 1e-9) - 1.0) * rel_vol
    flow_alpha = DECAYLINEAR(price_imb, 20)

    # 3. Residual Momentum: Beta-neutralized trend intensity with 40-bar decay
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 40)

    # 4. Liquidity Gate: Softened sigmoid (k=4) reduces turnover compared to k=8
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0)))

    # 5. Regime Adjustment: Smooth damping
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 40)
    regime_gate = 1.0 / (1.0 + np.exp(ZSCORE(vol_proxy)))

    # 6. Combined Alpha Construction: Weighted momentum, microstructure and flow
    raw_signal = (RANK(momentum) * liq_gate) + (0.5 * gap_alpha) - 0.3 * RANK(flow_alpha)

    # 7. Final adaptive smoothing: Increased to 20 bars to improve persistence/autocorrelation
    return RANK(DECAYLINEAR(raw_signal * regime_gate, 20))
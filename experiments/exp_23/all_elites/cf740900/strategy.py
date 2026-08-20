from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Captured overnight microstructure mean-reversion
    # Using gap dynamics to capture short-term sentiment shifts
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Volume-Price correlation: Captures liquidity-driven price pressure
    # High correlation between volume and returns often signals impending reversal
    vol_price_corr = CORR(ret, vol, 20)

    # 3. Residual momentum with R^2-based path quality filter
    # Use residual ret to isolate idiosyncratic movement from market beta
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum_base = DECAYLINEAR(resid_ret, 60)
    trend_quality = RSQUARE_T(resid_ret, 60)
    momentum = momentum_base * RANK(trend_quality)

    # 4. Macro-regime adjustment for FX volatility
    # Scaling exposure to reduce volatility in turbulent currency regimes
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (1.0 + fx_vol * 100)

    # 5. Amihud liquidity gate with softened intensity
    # Softer gate ensures participation during moderate liquidity states
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(5.0 * (amihud_rel - 1.0)))

    # 6. Combined signal construction
    # Blend momentum, volume-price pressure, and overnight mean-reversion
    raw_signal = (RANK(momentum) * liq_gate * regime_adj) - 0.3 * RANK(vol_price_corr) + 0.3 * gap_alpha

    # 7. Turnover-weighted Parkinson Regime gate to filter extreme vol regimes
    # Dampen signals during high-volatility environments where signal quality degrades
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    vol_proxy = DECAYLINEAR(parkinson**2, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 8. Final signal smoothing (15 bars)
    # Reduced window size (15 vs 21) to lower autocorrelation and increase responsiveness
    return RANK(DECAYLINEAR(raw_signal * regime_gate, 15))
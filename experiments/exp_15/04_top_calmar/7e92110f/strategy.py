from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data unstacking for vectorized operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    p_c = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    tr = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Beta-neutral idiosyncratic return: residualize ret against mkt_ret
    # This captures stock-specific strength, filtering out market beta exposure
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure: overnight gap + divergence
    # Gap captures overnight sentiment; divergence (Close-VWAP) captures intraday pressure
    gap = (o / p_c) - 1.0
    div = (c - vw) / (vw + 1e-12)
    micro_signal = gap + div

    # 3. Liquidity/Volatility scaling
    # Use Parkinson vol (H/L) and Amihud proxy to normalize the signal for stress
    parkinson_vol = (h / (l + 1e-12)).pow(2).rolling(60).mean()
    amihud = val / (ret.abs() + 1e-6)
    beta_liq = REGBETA(amihud, mkt_ret, 60)
    resid_liquidity = amihud - beta_liq.shift(1) * mkt_ret
    liquidity_score = RANK(resid_liquidity) * RANK(tr)
    risk_scalar = liquidity_score / (parkinson_vol + 1e-6)

    # 4. Macro-trend conditioning: 20-day trend on USDRUB
    # Faster regime indicator to improve recent-period performance (martin_recency)
    macro_trend = usdrub.rolling(20).mean().diff(5).apply(lambda x: (x > 0).astype(float) * 2 - 1)

    # 5. Signal integration: dampen raw signal and apply 180-day smoothing
    # 180-day DECAYLINEAR balances responsiveness with the low-churn constraint
    raw_signal = (resid_ret + micro_signal) * risk_scalar * macro_trend
    smoothed_signal = DECAYLINEAR(raw_signal, 180)

    # Final cross-sectional rank scaling
    return RANK(smoothed_signal)
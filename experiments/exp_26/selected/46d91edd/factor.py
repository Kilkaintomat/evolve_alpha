from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, REGBETA, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide frames for cross-sectional processing
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic Momentum: Beta-residualized returns isolate firm-specific alpha
    beta = REGBETA(ret, mkt_ret, 252)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Amihud Liquidity Proxy: Capture liquidity risk premiums
    # High value/volume ratio relative to return indicates price impact per unit of volume
    amihud = (resid_ret.abs() / (value + 1e-6)).rolling(30).mean()

    # 3. Macro Regime Gate: Scale signal by USDRUB trend to handle macro-exposure risk
    # Reducing exposure when USDRUB trends against the market helps drawdown management
    usr_trend = (usdrub / usdrub.shift(20)) - 1
    regime_gate = 1.0 / (1.0 + usr_trend.abs().rolling(60).mean())

    # 4. Integrate Mechanism: Combine Liquidity Risk with Momentum and Regime Gate
    # Using DECAYLINEAR for persistence and low turnover
    raw_signal = resid_ret * amihud * regime_gate
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # 5. Cross-sectional Ranking: Final alpha generation for the beta-neutral book
    return RANK(smoothed_signal)
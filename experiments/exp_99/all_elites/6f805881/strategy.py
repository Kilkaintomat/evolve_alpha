from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define tunable parameters for beta and momentum windows
    # Optimal beta window might vary depending on market regime and asset characteristics
    beta_window = 200 # tune: [120, 250] - Parent 2 had 250
    # Optimal momentum lookback windows are crucial for capturing trends effectively
    mom_long_window = 200 # tune: [120, 250] - Parent 2 had 252
    mom_short_window = 30 # tune: [10, 60] - Parent 2 had 21

    # Ensure long momentum window is always greater than short momentum window
    # This maintains the logical structure of a 'long-term minus short-term' momentum factor
    if mom_long_window <= mom_short_window:
        mom_long_window = mom_short_window + 1

    ret = panel["ret"].unstack("secid")  # Daily total returns for securities
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # Daily IMOEX return (same for all securities on a given day)

    # Calculate rolling beta for each security against the market
    # The beta_window is now tunable to find the optimal lookback period for beta estimation
    beta = REGBETA(ret, mkt, beta_window)

    # Calculate residual returns: security return minus market return adjusted by lagged beta
    # Lagging beta by one day ensures no look-ahead bias and simulates real-world application
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

    # Calculate momentum based on residual returns: long-term sum minus short-term sum
    # The momentum windows are now tunable to optimize for different market dynamics
    mom = TS_SUM(resid, mom_long_window) - TS_SUM(resid, mom_short_window)

    # Rank the momentum factor cross-sectionally
    # Higher residual momentum implies stronger idiosyncratic performance, which is desired for long positions
    return RANK(mom)
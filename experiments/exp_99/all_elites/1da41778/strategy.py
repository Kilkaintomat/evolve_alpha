from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, REGBETA, TS_SUM


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Residual Momentum Factor Calculation ---
    ret = panel["ret"].unstack("secid")  # Daily total returns of securities
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # Daily return of IMOEX (same for all securities on a given day)

    # Calculate rolling annual beta of each security against the market.
    # Using a 250-day window for beta calculation to provide a stable, long-term market relationship estimate.
    beta = REGBETA(ret, mkt, 250)

    # Calculate residual returns: security return minus yesterday's beta times market return.
    # This removes the market-wide component from the security's return, focusing on idiosyncratic performance.
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

    # Calculate momentum on residual returns using a 126-day long window and a 10-day short window.
    # This aims to capture medium-term idiosyncratic momentum, excluding very short-term noise or reversal effects.
    # The windows are tuned to explore different market cycle sensitivities.
    mom_resid_long_window = 126  # Tuned long window for residual momentum
    mom_resid_short_window = 10  # Tuned short window for residual momentum
    mom_resid = TS_SUM(resid, mom_resid_long_window) - TS_SUM(resid, mom_resid_short_window)

    # --- Factor Ranking ---
    # Rank the residual momentum factor cross-sectionally. NaN values abstain from ranking.
    # Ranking helps normalize the factor across securities and prepares it for portfolio construction.
    combined_factor = RANK(mom_resid)

    return combined_factor
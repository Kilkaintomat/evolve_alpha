from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, REGBETA, SCALE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные полные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # дневная доходность IMOEX (одна на дату)

    # Calculate rolling beta of each security against the market
    # Using a 250-day window for beta calculation to capture annual market sensitivity
    beta = REGBETA(ret, mkt, 250)

    # Calculate residual returns by subtracting market-driven returns
    # Beta is shifted by one day to avoid look-ahead bias, as today's beta predicts tomorrow's market sensitivity
    resid_ret = ret.sub(beta.shift(1).mul(mkt, axis=0))

    # Calculate Amihud illiquidity using the absolute value of residual returns
    # This aims to capture idiosyncratic illiquidity, removing market-wide effects
    # Scaled by 1e6 for numerical manageability, though ranking is scale-invariant
    # `.where(value > 0)` protects against division by zero for securities with no trading value
    illiq_resid = 1e6 * resid_ret.abs() / value.where(value > 0)

    # Compute the 63-day (approx 3 months) trailing mean of the residual illiquidity
    # A longer window provides a smoother signal, reducing noise from daily fluctuations
    smoothed_illiq = TS_MEAN(illiq_resid, 63)

    # Scale the smoothed illiquidity cross-sectionally before ranking
    # This normalizes the distribution and can improve the quality of the ranking by mitigating extreme outliers
    scaled_illiq = SCALE(smoothed_illiq)

    # Rank the scaled illiquidity: higher values indicate higher illiquidity (and expected premium)
    # The factor seeks to identify and long names with higher idiosyncratic illiquidity
    return RANK(scaled_illiq)
from __future__ import annotations

import pandas as pd

from helper import EMA, RANK, REGBETA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные полные доходности бумаг
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # дневная доходность IMOEX (одна на дату)

    # Calculate beta with a shorter, more responsive window (63 bars) to capture dynamic market exposure.
    # This addresses the 'beta_window_tuning' insight to improve residual accuracy.
    beta = REGBETA(ret, mkt, 63)

    # Calculate residuals: return minus market return adjusted by lagged beta.
    # beta.shift(1) prevents look-ahead, using the previous day's beta to calculate today's residual.
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

    # Calculate momentum using Exponential Moving Averages (EMA) of residuals.
    # This addresses the 'add_smoothing_or_decay' insight to reduce noise and improve signal quality.
    # EMA with a span of 252 for the long-term component (approx. 1 year).
    long_ema_resid = resid.ewm(span=252, adjust=False).mean()
    # EMA with a span of 21 for the short-term component (approx. 1 month).
    short_ema_resid = resid.ewm(span=21, adjust=False).mean()

    # The factor is the difference between long-term and short-term smoothed residual momentum.
    # This retains the '12-1' structure but with smoothed components for better signal quality.
    mom = long_ema_resid - short_ema_resid

    # Rank the momentum cross-sectionally to generate the final factor.
    # Higher ranks indicate stronger positive residual momentum, aligning with the beneficial 'residual_momentum_mechanism'.
    return RANK(mom)
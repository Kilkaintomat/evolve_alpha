from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, REGBETA, SCALE, DELTA, SIGN, ZSCORE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные полные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    px = panel["adj_close"].unstack("secid")  # скорректированные цены для нового фактора
    vol = panel["volume"].unstack("secid")  # объёмы в штуках для нового фактора
    turnover = panel["turnover"].unstack("secid") # turnover for normalization
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # дневная доходность IMOEX (одна на дату)

    # Calculate rolling beta of each security against the market
    # Using a 210-day window for beta calculation to be more responsive to recent market conditions
    beta = REGBETA(ret, mkt, 210)

    # Calculate residual returns by subtracting market-driven returns
    # Beta is shifted by one day to avoid look-ahead bias, as today's beta predicts tomorrow's market sensitivity
    resid_ret = ret.sub(beta.shift(1).mul(mkt, axis=0))

    # --- New price-volume interaction factor (inspired by OBV and price path quality) ---
    # Calculate raw daily price change
    delta_px = DELTA(px, 1)

    # Calculate cumulative volume flow based on price direction
    # Using SIGN(delta_px) to capture the direction of the price move, multiplied by volume
    volume_flow = (SIGN(delta_px) * vol.fillna(0)).cumsum()

    # Calculate the slope of the volume flow over a 42-day window
    # A shorter window for slope captures more recent trends
    volume_flow_slope = DELTA(volume_flow, 42)

    # Normalize the slope by the average daily turnover over a 252-day window
    # Normalizing by turnover accounts for differences in liquidity and outstanding shares across securities
    normalized_volume_flow_slope = volume_flow_slope / TS_MEAN(turnover, 252)
    # --- End of new factor calculation ---

    # Scale the residual returns to combine them with the new volume factor
    scaled_resid_ret = ZSCORE(TS_MEAN(resid_ret, 21))
    
    # Combine the residual returns and the normalized volume flow slope
    # Taking the mean after scaling both ensures neither dominates and provides a blended signal
    # ZSCORE is applied to ensure a standardized cross-sectional distribution
    combined_factor = ZSCORE(scaled_resid_ret + ZSCORE(normalized_volume_flow_slope))

    # Rank the combined factor: higher values indicate stronger combined signal
    return RANK(combined_factor)
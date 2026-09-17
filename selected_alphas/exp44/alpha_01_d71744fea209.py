from helper import *

def entrypoint(panel: pd.DataFrame):
    # 1. Unstack required fields to wide format (begin x secid)
    adj_close = panel['adj_close'].unstack()
    volume = panel['volume'].unstack()
    value = panel['value'].unstack()
    mkt_ret = panel['mkt_ret'].unstack() # Identical columns per row

    # 2. Calculate Hourly Returns
    ret = adj_close.pct_change(1)

    # 3. Calculate Volume Intensity (relative to 1-week/50-bar rolling average)
    # This captures whether current trading activity is unusually high.
    vol_ma = TS_MEAN(volume, 50)
    vol_intensity = volume / vol_ma

    # 4. Mechanism: Liquidity-Driven Mean Reversion
    # We look for large returns that occur on high volume intensity.
    # High volume often indicates the climax of a move in the hourly MOEX cross-section.
    price_shock = ret * vol_intensity
    
    # 5. Apply a 1-day (10-bar) smoothing to capture the exhaustion phase
    exhaustion_signal = TS_MEAN(price_shock, 10)

    # 6. Beta Neutralization
    # Estimate rolling 250-bar beta to the market
    beta = REGBETA(ret, mkt_ret, 250)
    
    # Subtract the market component: raw_signal - beta * market_return
    # We use SHIFT(beta, 1) to ensure no lookahead in the beta estimation
    neutral_signal = exhaustion_signal.sub(SHIFT(beta, 1).mul(mkt_ret.iloc[:, 0], axis=0), axis=0)

    # 7. Cross-sectional transformation
    # We short the 'exhaustion' (high positive shock) and long the 'capitulation' (high negative shock).
    # Using ZSCORE to provide magnitude and RANK for robustness, then taking the negative.
    alpha = -ZSCORE(RANK(neutral_signal))

    return alpha
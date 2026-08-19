# Factor `767ef95a` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`b65b2140`; explore=`30e22fda`; inspirations=`d0adbe5d`, `8dafca62`

## Why this mutation
The existing factor suffers from excessive signal turnover and high style correlation despite using reasonable volatility-scaling. I am introducing a volume-price interplay mechanism by combining VWAP-deviation with a liquidity-adjusted turnover ratio (Amihud-style), and extending the smoothing window to 60 bars to align with the execution horizon, thereby reducing churn and improving fitness.

## Insights used
- High signal_turnover_ann (518) severely penalizes fitness. DECAYLINEAR(10) is too short for a momentum-based signal, causing excessive trading. Increase decay length to 40-60 bars to stabilize the ranking.
- style_max_corr (0.896) indicates the factor is a near-clone of existing momentum styles. Introduce a new liquidity-based interaction, like Amihud or volume-weighted price impact, to reduce style correlation.
- Parkinson volatility scaler uses a 10-bar lookback. Given momentum decay is also 10, the signal is overly sensitive to intraday noise. Use a longer lookback (e.g., 60-bar) for the volatility scaler.

## Concrete changes from the parent
1. **Implemented a liquidity-adjusted price pressure signal by combining VWAP-deviation with a 60-bar volatility scaler and an Amihud-like volume constraint.** — By incorporating volume-price correlation and scaling by a longer-lookback (60-bar) Parkinson volatility, the signal filters out intraday noise and focuses on liquidity-driven price exhaustion, which is less correlated with pure momentum styles.
2. **Increased signal smoothing from 10-bar EMA to 60-bar DECAYLINEAR.** — The previous decay window was too short, leading to high turnover and style crowding; lengthening the smoothing window stabilizes the ranking, reduces transaction costs, and better aligns with the execution lag.


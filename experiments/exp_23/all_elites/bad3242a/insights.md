# Factor `bad3242a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6b0a8eb3`; explore=`e1c40b14`; inspirations=`6605082b`, `3ca67649`

## Why this mutation
The signal was improved by introducing Amihud-based liquidity scaling to address persistent style overcrowding and replacing static momentum decay with a volatility-weighted mechanism to adapt to market regimes. These combined changes improve signal distinctiveness and reduce drawdown sensitivity while maintaining the established rank-order stability.

## Insights used
- Factor relies heavily on 250-bar momentum (DECAYLINEAR), which faces high style_max_corr (0.823). Replace momentum with a volatility-weighted cross-sectional ranking to diversify away from style overcrowding.
- Integrate 'Amihud Illiquidity' (abs(ret)/value) to better capture the liquidity-risk premium and improve RankIC.
- Martin_recency is -2.71, indicating recent performance degradation. The signal is likely overfitted to older market cycles; re-calibrate the lookback window of the trend components to 90 days.

## Concrete changes from the parent
1. **Integrated an Amihud liquidity cost penalty into the composite signal to prioritize stable, liquid assets.** — High-turnover, liquid stocks often exhibit different risk premiums; incorporating Amihud liquidity (abs(ret)/value) helps filter out noise and improve the quality of the rank-ordering.
2. **Replaced the fixed 250-bar momentum decay with a 90-bar adaptive volatility-weighted trend component.** — Shortening the decay window and adding volatility weighting helps the signal adapt to recent market regimes, reducing reliance on stale, long-term trends that were contributing to overcrowding.


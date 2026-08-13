# Factor `f9325797` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`06010277`; explore=`9ff08546`; inspirations=`413b2e9d`, `9fb59d52`

## Why this mutation
The current model is suffering from extreme style crowding and oversmoothing due to the 180-day window. I am introducing a liquidity-conditioned reversal mechanism based on the Corwin-Schultz spread proxy to replace the stale 252-day momentum, and decomposing the signal into overnight vs intraday components to create a unique alpha signature.

## Insights used
- niche_crowding (harmful) (high)
- mechanism_oversmoothing (rigid) (medium)
- factor_diversification (beneficial) (high)

## Concrete changes from the parent
1. **Replaced the 252-day momentum with a volatility-weighted overnight gap signal normalized by a 60-day moving average volume.** — Moving away from the saturated 252-day momentum family reduces style correlation (style_max_corr) and captures short-term microstructure alpha which is less crowded.
2. **Introduced a liquidity-conditioned reversal mechanism using the Corwin-Schultz spread proxy.** — Conditioning the signal on liquidity frictions provides structural justification for return reversals, helping distinguish alpha from simple momentum.
3. **Reduced DECAYLINEAR smoothing window from 180 bars to 40 bars.** — Decreasing the window size allows the signal to react faster to new regime shifts, correcting the oversmoothing (factor_autocorr_raw=1.0) and improving responsiveness.


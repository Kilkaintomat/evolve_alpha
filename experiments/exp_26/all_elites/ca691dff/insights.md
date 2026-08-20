# Factor `ca691dff` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7d327e23`; explore=`dcc1fcb8`; inspirations=`48bf0958`, `699742ea`

## Why this mutation
I am introducing a rolling Calmar-based risk gate to replace the rigid Parkinson volatility filter, which has historically suffered from high signal-to-noise ratio. By combining this with an increased smoothing window to stabilize turnover and leverage the identified liquidity-microstructure anomaly, I expect to improve both Sharpe and Martin recency.

## Insights used
- The vol_gate (1 / (1 + RANK(vol)^2)) is too aggressive. Use a softer sigmoid or square root decay on the rank to ensure high-volatility names aren't completely excluded from the cross-section.
- Amihud interaction in micro_reversion is underutilized.
- Increasing the internal smoothing of the trend component (currently DECAYLINEAR 60/120) towards 252 would stabilize the strategy.

## Concrete changes from the parent
1. **Replaced the binary Parkinson volatility gate with a soft logarithmic decay based on the rolling Calmar ratio.** — The previous Parkinson gate was overly aggressive, often suppressing coverage. A rolling risk-reward metric ensures that only assets with poor recent risk-adjusted performance are penalized, preserving cross-sectional diversity.
2. **Increased the EMA smoothing window from 3 to 15 bars.** — High turnover was identified as a drag on fitness. Increasing the smoothing window forces the signal to capture persistent alpha rather than daily microstructure noise, reducing turnover-related costs.
3. **Enhanced Amihud liquidity modulation by log-transforming the interaction term.** — Log-transforming the liquidity proxy prevents extreme values in illiquid names from blowing out the signal, leading to more stable beta-neutral rankings.


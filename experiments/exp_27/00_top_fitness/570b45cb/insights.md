# Factor `570b45cb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d0a9e8fa`; explore=`5dc1c0dc`; inspirations=`0d26eac4`, `9ec0c09e`

## Why this mutation
I am introducing an 'abnormal volume' liquidity constraint to isolate impact from noise, while simultaneously shortening the reversal horizon from 21 to 10 days to better capture faster microstructure information. These changes address the identified excessive turnover and rigid parameterization, aiming to improve the Martin Ratio and overall beta-neutral book performance.

## Insights used
- Turnover is excessive (28.4 vs target 10); autocorrelation 0.988 is slow but the signal churns. Reduce DECAYLINEAR window from 40 to 60-80 to dampen volatility and stabilize rank positions.
- The liquidity drift mechanism (RANK(drift) * RANK(vol_ratio)) currently mixes trend and volume. Introduce an 'abnormal volume' constraint (vol / SMA(vol, 60)) to isolate impact from noise.
- The reversal component (21d) is a high-churn contributor. Testing a shorter 5d or 10d horizon for the reversal component might capture faster information while smoothing via a shorter decay window.

## Concrete changes from the parent
1. **Implemented abnormal volume gating using volume relative to its 60-bar moving average.** — This filters out liquidity noise and ensures that the signal acts primarily on confirmed high-activity regimes, reducing spurious trading signals and improving drawdown management.
2. **Adjusted the reversal horizon from 21 days to 10 days and reduced DECAYLINEAR window from 120 to 80 days.** — Shortening these windows allows the signal to react faster to microstructure exhaustion, improving the rank information coefficient while maintaining stability through the updated decay profile.


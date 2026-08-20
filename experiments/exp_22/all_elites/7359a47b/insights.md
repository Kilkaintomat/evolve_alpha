# Factor `7359a47b` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`3c95ccc4`; explore=`c9c913b3`; inspirations=`ed89bdaa`, `3826fa10`

## Why this mutation
I am introducing a path-quality metric (Trend R^2) to replace the saturated 126-day momentum, and combining it with a microstructure-based liquidity signal (Amihud) to lower style_max_corr and improve signal quality. This addresses the high autocorrelation and style saturation while maintaining lower turnover through a shorter smoothing window.

## Insights used
- The factor relies on momentum (126-day) which is a saturated family.
- Introduce microstructure signal like Amihud (price-volume interplay) to differentiate the mechanism from existing style anchors.
- Factor autocorrelation is 0.993, indicating very slow churn. Adjust DECAYLINEAR window from 30 to a lower value to test IC decay horizon.

## Concrete changes from the parent
1. **Replaced simple trend persistence with a path-quality metric (trend R^2 of log-prices) to identify reliable momentum signals.** — Simple momentum is saturated; path quality helps differentiate true trends from noisy price action, improving the information content of the signal.
2. **Introduced an Amihud liquidity proxy based on the ratio of absolute returns to dollar volume.** — This microstructure anomaly differentiates the signal from pure momentum, helping to lower style_max_corr and exploit liquidity-based price inefficiency.


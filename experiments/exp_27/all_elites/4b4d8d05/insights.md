# Factor `4b4d8d05` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`775f0ce7`; explore=`1a71c15c`; inspirations=`70e7d9ce`, `5fc6066c`

## Why this mutation
The refined strategy addresses signal persistence issues by shortening the DECAYLINEAR window and incorporates a daily return reversal component to capture short-term mean reversion. By replacing the overly restrictive Amihud liquidity gate with a more responsive volume-volatility interaction, we aim to improve both coverage and signal sensitivity to microstructure anomalies.

## Insights used
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Reduced smoothing window and integrated short-term reversal.** — Decreasing the signal decay window improves responsiveness to intraday shocks, while adding a reversal component counters excessive signal persistence, lowering the rank autocorrelation and signal decay horizon.
2. **Replaced static Amihud liquidity gate with a dynamic volume-volatility interaction.** — Moving away from rigid threshold-based liquidity gates allows the factor to capture alpha in varying market regimes without being prematurely suppressed by stale Amihud calculations.


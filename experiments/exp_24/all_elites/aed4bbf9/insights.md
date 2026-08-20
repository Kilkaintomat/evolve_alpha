# Factor `aed4bbf9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`89003153`; explore=`526c8d38`; inspirations=`f0519a21`, `4582ead2`

## Why this mutation
The factor is currently too slow (autocorrelation 0.998), leading to stale signals. I am reducing the smoothing windows (DECAYLINEAR) and replacing the rigid path-quality dampener with a more dynamic, volatility-adjusted filter to improve responsiveness and drawdown management.

## Insights used
- parameter_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Reduced smoothing window (DECAYLINEAR) from 60 to 30 days and replaced the static path-quality coefficient with a more sensitive adaptive scale.** — This increases signal responsiveness to capture short-term alpha while keeping the turnover cost within reasonable bounds; the adaptive scaling prevents over-dampening during volatile regimes.
2. **Introduced a Corwin-Schultz-like spread estimator factor and a volume-weighted VWAP-Close divergence.** — Adding microstructural friction and intraday pressure indicators provides new alpha sources that are style-independent from the existing momentum/liquidity factors.


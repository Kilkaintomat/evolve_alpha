# Factor `9f7c5ac6` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`ac2d905b`; explore=`8eeb46bf`; inspirations=`524e89a1`, `2b547bd7`

## Why this mutation
The current momentum-based mechanisms are saturated, style-crowded, and display excessive persistence. By shifting to a microstructure-based mechanism—specifically incorporating the Corwin-Schultz spread estimator to capture liquidity frictions—we introduce an independent alpha source that avoids the style-crowding inherent in return-slope variants.

## Insights used
- [mechanism_design][beneficial][high]
- [new_mechanism][beneficial][high]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Replaced price-slope momentum with a microstructure-based liquidity anomaly.** — High autocorrelation and style correlation in momentum factors often stem from using price-trend information. Moving to microstructure signals like intraday high/low ratios helps capture price discovery frictions, which are structurally distinct from trend-following.
2. **Introduced a rolling Corwin-Schultz spread proxy using high-low price ratios.** — Calculates the log-ratio of high/low prices over 2 days to estimate bid-ask spreads, which provides a proxy for liquidity risk. This signal is less sensitive to market-wide volatility and more to name-specific microstructure, providing better signal diversity.


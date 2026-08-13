# Factor `03a605f3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6729f259`; explore=`1ba3e7c6`; inspirations=`d6a9c5f3`, `86ac84e8`

## Why this mutation
I am introducing a volatility-adjusted momentum mechanism that replaces static distance-to-high with a more responsive 60-day trend measure, while reducing the smoothing window to decrease signal lag and autocorrelation. The interaction term between Amihud and gap is added to identify overnight liquidity-conditional alpha, which aligns with recent fitness-improving trends.

## Insights used
- [strategy_mutation][beneficial][medium]: The factor uses DECAYLINEAR(140) for smoothing, resulting in a very high rank autocorrelation (0.996). While low turnover is good, the signal may be overly stagnant. Shift toward faster response.
- [strategy_mutation][beneficial][high]: Current raw_signal relies on a linear combination of liquidity and price indicators. Introduce interaction terms between Amihud and gap to capture liquidity-conditional overnight behavior.
- [strategy_mutation][beneficial][medium]: The dist_high feature (distance to 252-day high) has a small weight (0.1). Given low RankIC, increasing the weight or testing a shorter lookback (e.g., 60-day) may improve signal capture.

## Concrete changes from the parent
1. **Reduced signal smoothing window from DECAYLINEAR(140) to DECAYLINEAR(60).** — High rank autocorrelation (0.996) indicates the factor is too slow to react to new information. Reducing the smoothing window increases signal responsiveness (improving rank_icir_recency) while still keeping turnover within acceptable bounds.
2. **Replaced 252-day dist_high with a 60-day price trend measure and added an interaction term between Amihud and gap.** — The 252-day window was too slow for the current market regime. Shortening the window to 60 days captures more relevant trends, and the interaction term between gap (overnight risk) and Amihud (liquidity friction) better isolates alpha from liquidity-driven execution noise.
3. **Softened the market regime filter by reducing the tanh multiplier from 10 to 5.** — A high multiplier makes the regime filter too binary. A softer slope allows for gradual participation, which reduces the severity of regimes flips and improves the stability of the long-short book.


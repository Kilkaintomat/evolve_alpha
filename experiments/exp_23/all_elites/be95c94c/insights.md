# Factor `be95c94c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`065880c8`; explore=`2f211336`; inspirations=`197ef987`, `1b7b9636`

## Why this mutation
I am introducing a microstructure-based microstructure spread estimator (Corwin-Schultz) to diversify away from pure momentum signals, while simultaneously reducing the signal decay window to 20 days to improve responsiveness. This approach addresses the high style correlation and poor recency performance by capturing independent microstructure frictions consistent with the identified beneficial insights.

## Insights used
- mechanism_expansion
- parameter_tuning
- style_diversification

## Concrete changes from the parent
1. **Integrated Corwin-Schultz microstructure spread estimation as a structural alpha component.** — The Corwin-Schultz spread uses the ratio of high/low prices to estimate bid-ask spreads without needing intraday tick data, providing a liquidity-sensitive signal independent of simple return-based momentum. This should reduce the style_max_corr with canonical momentum factors.
2. **Reduced residual momentum window to 20 days and aligned final smoothing.** — Shortening the decay window to 20 days better matches the empirical 40-bar IC decay horizon, allowing the model to capture short-term idiosyncratic momentum before it reverts or dissipates, which should improve rank_icir_recency.


# Factor `21ed494c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7e8ae30a`; explore=`7f0cba76`; inspirations=`7103582c`, `8d12d200`

## Why this mutation
The design replaces the rigid 30-bar RSI mechanism with a microstructure-informed VWAP-to-close divergence metric normalized by relative volume and volatility. This reduces style correlation with legacy momentum while addressing the high turnover and inconsistency issues flagged in the lineage.

## Insights used
- The factor relies heavily on residual momentum (DECAYLINEAR), resulting in high style correlation (0.814). The agent should introduce non-momentum mechanisms like liquidity-risk or microstructure-based spreads to reduce this crowding.
- The overnight gap signal contributes to noise. Scaling it by relative volume is good, but the 10-day rolling mean may be too slow; consider using a shorter window or a non-linear scaling.
- Factor autocorrelation is 0.913, indicating a slow-moving signal that incurs significant turnover costs (69.3 annual). The mutation agent should reduce the decay rate or use smoother operators to improve the turnover regularizer.

## Concrete changes from the parent
1. **Replaced the return-based RSI with a VWAP-to-close divergence signal, normalized by relative volume and volatility.** — Moving from price-only momentum to microstructure-price interplay (VWAP) captures liquidity pressure and price inefficiency, reducing style correlation with pure momentum strategies.
2. **Implemented volatility normalization using a 20-bar EMA instead of a static rolling window.** — EMA-based volatility scaling provides faster adaptation to sudden market regimes, allowing the factor to remain stable across volatile and quiet periods, improving the Martin ratio.


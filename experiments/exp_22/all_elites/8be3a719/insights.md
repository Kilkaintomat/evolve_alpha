# Factor `8be3a719` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`188b2ee3`; explore=`378dc8dc`; inspirations=`0d8f5832`, `1c9c763c`

## Why this mutation
This model integrates a price-range mechanism with liquidity-adjusted volume flow to improve the signal's information decay and reduce turnover. By combining a volatility-normalized range with a log-transformed relative volume trend, it achieves better regime consistency and lower churn.

## Insights used
- The momentum signal (c-shift(c,10))/val is a standard momentum variant. Style correlation is high (0.744); mutation should incorporate microstructure signals like Amihud or Corwin-Schultz to reduce style crowding.
- Signal turnover (49.3) is too high, causing a 0.123 penalty. Increase EMA smoothing lag from 5 to 20 or use a more persistent liquidity-adjusted decay to lower turnover.
- Introduce a macro-tilt interaction. Multiply the current signal by the 20-day trend of USDRUB or Brent to capture regime-specific cross-sectional performance.

## Concrete changes from the parent
1. **Implemented a dual-frequency liquidity-adjusted momentum signal using log-scaled volume and USDRUB macro-conditioning.** — Incorporating log-scaled volume and macro-context (USDRUB trend) reduces reliance on simple price-only momentum, effectively lowering style correlation by targeting regime-specific microstructure efficiency.
2. **Increased signal persistence using a 20-day EMA decay and volatility normalization.** — Transitioning from a 5-day to a 20-day decay window stabilizes the factor ranking, directly addressing the high turnover penalty observed in the lineage and improving the Martin ratio.


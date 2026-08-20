# Factor `1d57894b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1c9447fc`; explore=`83e13785`; inspirations=`b0bd85d0`, `1c84d2e1`

## Why this mutation
The current signal suffers from high turnover and noise due to reliance on a simple VWAP-deviation. By integrating a volatility-scaled microstructure pressure component along with a short-term delta-return reversal, we transform the signal into a more stable and cross-sectionally consistent alpha factor that addresses both the high autocorrelation and the noise-driven turnover penalty.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Integrated a rolling volatility divisor for price-pressure signals and added a 5-day return reversal component.** — Normalizing by volatility reduces the influence of high-volatility, noisy stocks on the signal. The short-term delta reversal complements the long-horizon VWAP-pressure, creating a more balanced signal that captures both microstructure exhaustion and mean reversion.
2. **Replaced the simple 60-bar EMA with a more robust cross-sectional ZSCORE normalization before final ranking.** — ZSCORE forcing improves cross-sectional consistency and reduces the impact of outliers in the price-pressure calculation, which stabilizes the factor's ranking and helps control the turnover regularizer.


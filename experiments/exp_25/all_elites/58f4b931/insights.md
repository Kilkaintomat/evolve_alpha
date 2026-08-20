# Factor `58f4b931` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c3c2984d`; explore=`1d5052f5`; inspirations=`6788978b`, `775c3483`

## Why this mutation
I am replacing the high-turnover EMA-based momentum with a lower-frequency microstructure alpha factor. By combining a 21-day reversal with a trend-relative liquidity pressure metric and smoothing it via a long-horizon DECAYLINEAR, I address both the signal turnover issue and the need for structural (non-momentum) alpha.

## Insights used
- [mechanism_redundancy][harmful][high]
- [turnover_optimization][rigid][medium]
- [feature_engineering][beneficial][high]

## Concrete changes from the parent
1. **Replaced the fragile short-term momentum EMA(10) with a 60-bar DECAYLINEAR smoothing for lower churn.** — High turnover (55.4) was a primary fitness drain; linear decay over a longer horizon provides stable weightings that reduce unnecessary trading while maintaining signal persistence.
2. **Introduced a 21-day reversal mechanism and liquidity pressure differential as the core alpha driver.** — Standard momentum is crowded (style_max_corr=0.4-0.7); shifting toward a 21-day mean-reversion filter based on price-VWAP deviations captures microstructure inefficiencies that are structurally distinct from momentum.


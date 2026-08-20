# Factor `56c9da5d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4e778f3f`; explore=`e37f5e5c`; inspirations=`bee5edcc`, `6a7b2efe`

## Why this mutation
The current signal suffers from high style correlation and excessive stability due to over-smoothing (EMA 20). I am introducing a volume-conditioned reversal mechanism to capture faster microstructure opportunities and using a shorter 10-day smoothing window to increase responsiveness, while utilizing the proven Parkinson volatility gate to maintain risk-adjusted reliability.

## Insights used
- strategy_mutation[beneficial][high]
- turnover_optimization[rigid][medium]
- mechanism_design[beneficial][medium]

## Concrete changes from the parent
1. **Introduced a volume-conditioned reversal component using intraday return and volume surge detection.** — Adding a non-linear interaction between intraday returns and volume shocks helps identify mean-reverting institutional exhaustion, improving decay and reducing style correlation with pure momentum.
2. **Reduced signal smoothing window from EMA(20) to EMA(10).** — A shorter window increases responsiveness to fast-moving microstructure signals, directly addressing the low RankIC and high autocorrelation identified in the parent metrics.
3. **Enhanced volatility gating by applying the Parkinson-Vol range measure to the reversal component.** — Scaling the reversal signal by inverse Parkinson volatility dampens trade activity during high-noise, high-volatility regimes, protecting the short leg of the beta-neutral book.


# Factor `7ca6bd13` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`87ae893c`; explore=`8b47d55f`; inspirations=`c13bf00c`, `ba8ab848`

## Why this mutation
I am introducing a macro-conditional trigger based on the USDRUB trend to modulate the signal intensity in regimes with high FX volatility, and I am replacing the aggressive vol-term-struct scaler with a milder log-dampener to improve signal stability. These changes address the poor Martin recency and high turnover by adapting the mechanism to regime shifts and smoothing the signal scaling.

## Insights used
- [strategy_mutation][fragile][high]: Martin recency (-2.93) is poor, indicating inconsistent returns per drawdown. This suggests the factor's alpha is regime-dependent. Add a macro-conditional trigger (e.g., USDRUB trend) to switch off in poor regimes.
- [threshold_tuning][rigid][medium]: The 'scale = 1.0 / (vol_term_struct + 1e-9)' component is intended to dampen high-vol, but the scaling is too aggressive, leading to unstable signal ranking. Replace with a milder log-based dampener.

## Concrete changes from the parent
1. **Integration of a macro-conditional regime trigger using the USDRUB exchange rate trend.** — By incorporating a 20-day trend of USDRUB, we can attenuate signal exposure during periods of currency instability, which helps insulate the strategy during drawdowns and improves consistency (Martin Recency).
2. **Transition from direct inverse vol scaling to a log-dampened scaling mechanism.** — Replacing a direct 1/x scaling with 1/log(1+x) reduces the aggressiveness of the penalty during high volatility regimes, leading to a more stable ranking with lower turnover.


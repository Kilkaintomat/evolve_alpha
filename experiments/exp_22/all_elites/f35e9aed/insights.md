# Factor `f35e9aed` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`70c1dbc6`; explore=`043ec230`; inspirations=`ba7499e5`, `ad7dcd5f`

## Why this mutation
I am addressing the high turnover and inconsistent performance by optimizing the smoothing window and introducing a robust, volatility-scaled regime filter. By shifting the trend weighting toward the slower 40-day component and incorporating a normalized gap anomaly, the signal gains both persistence and idiosyncratic liquidity sensitivity, directly addressing the identified fragile and rigid patterns.

## Insights used
- turnover_optimization
- strategy_mutation
- feature_engineering

## Concrete changes from the parent
1. **Increased signal smoothing horizon and adjusted momentum blending.** — Replacing a 12-day DECAYLINEAR smoothing with a 20-day window reduces signal churn and improves autocorrelation, while shifting the momentum blend from 0.4/0.6 to 0.2/0.8 prioritizes slower, more persistent alpha trends.
2. **Normalized the gap anomaly cross-sectionally.** — Replacing a global scale with a ZSCORE-normalized gap anomaly ensures the signal remains robust across varying market volatility regimes, preventing outlier noise from dominating the cross-section.
3. **Applied dynamic volatility scaling specifically to the trend component.** — By applying the dampener only to the trend signal rather than the entire composite, we retain mean-reversion signals during high volatility while protecting momentum from regime-induced noise.


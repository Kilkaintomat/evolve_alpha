# Factor `c92e74df` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`19db83bc`; explore=`8c1a9881`; inspirations=`ba181412`, `a5ab777b`

## Why this mutation
I integrated an intraday liquidity shock component to capture microstructure anomalies and replaced the blunt volatility divider with a more stable, smoothed rank-based normalization to improve signal robustness and reduce sensitivity to extreme regimes. These changes address the identified high turnover and Martin ratio deficiencies by refining the signal composition while preserving the structural framework.

## Insights used
- turnover_optimization
- new_mechanism
- risk_adjustment

## Concrete changes from the parent
1. **Introduced a volume-shock liquidity component (daily volume / 20-day average volume).** — Adding a relative volume shock proxy captures hidden frictions and liquidity-driven momentum not reflected in price-only signals. This helps the factor identify names facing immediate liquidity reassessment.
2. **Replaced return-volatility normalization with a rank-based dispersion penalty.** — Direct division by standard deviation is prone to noise and extreme outliers. Using rank-based normalization stabilizes the signal, ensuring that volatility regimes dampen the signal smoothly rather than through volatile ratios.
3. **Decoupled smoothing windows by applying EMA to component signals before final synthesis.** — Smoothing individual components before aggregation reduces internal churn and makes the final signal more persistent, aligning better with the 252-day horizon while reducing turnover-related costs.


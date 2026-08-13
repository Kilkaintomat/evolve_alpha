# Factor `3fd93053` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`613ded6d`; explore=`1d67e6ca`; inspirations=`04060a15`, `9e71cb36`

## Why this mutation
The prior strategy suffered from excessive turnover and a lack of microstructure-specific information, leading to high decay and poor beta-neutral performance. This implementation replaces the noisy regime-sign with a smoother market-correlation gate and introduces Corwin-Schultz microstructure liquidity metrics to provide more durable alpha, balancing responsiveness with lower turnover.

## Insights used
- turnover_optimization
- mechanism_expansion
- signal_mechanics

## Concrete changes from the parent
1. **Integrated Corwin-Schultz spread proxy to capture liquidity frictions, replacing purely return-based momentum.** — Microstructure-based signals like Corwin-Schultz provide different information than price returns, reducing style correlation and improving beta-neutral book construction.
2. **Replaced short-window regime signs with a 40-day correlation between asset returns and market returns.** — Correlation-based gates are naturally more stable than rolling signs, reducing signal flip frequency and turnover churn.
3. **Increased DECAYLINEAR smoothing window to 120 bars.** — Matches the 126-bar fitness measurement blocks, directly targeting the turnover penalty and reducing rank churn.


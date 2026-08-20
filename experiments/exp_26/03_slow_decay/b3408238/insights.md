# Factor `b3408238` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`41af55b2`; explore=`bc8a03c1`; inspirations=`c9245bc9`, `627411ae`

## Why this mutation
This evolution synthesizes proven momentum and liquidity signals while addressing the high turnover and poor Martin ratio observed in the parent by implementing a more robust volatility-adjusted momentum and a calendar-seasonality filter. By utilizing non-linear macro gates and refined microstructure proxies, the architecture seeks to improve signal consistency while maintaining independence from canonical styles.

## Insights used
- turnover_optimization
- mechanism_refining
- risk_adjustment

## Concrete changes from the parent
1. **Replaced simple signal smoothing with a decay-weighted momentum component and a 20-day EMA target.** — High turnover was a significant detractor in previous generations; normalizing signal decay helps prioritize persistent information while keeping turnover stable.
2. **Integrated a calendar seasonality signal based on historical return signatures.** — Adding a structural, non-price-action component like seasonality diversifies alpha sources and reduces reliance on momentum, improving long-term signal robustness.
3. **Implemented non-linear volatility dampening using Parkinson range normalized by a long-term rolling mean.** — Rigid volatility gates were over-dampening signals in volatile regimes; a smoother, relative normalization preserves signal dispersion across different market conditions.


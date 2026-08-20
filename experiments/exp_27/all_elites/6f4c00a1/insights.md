# Factor `6f4c00a1` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`e1999c91`; explore=`19a19c92`; inspirations=`ba950efc`, `823a1c29`

## Why this mutation
Combining microstructure flow proxy with overnight price-gap signals creates a multi-layered alpha structure that is more robust than single-component signals. This approach directly addresses the turnover issue by using a multi-scale smoothing strategy.

## Insights used
- [turnover_optimization]
- [indicator_innovation]
- [risk_management]

## Concrete changes from the parent
1. **Integrated an overnight gap component (log(open/previous_close)) to add microstructure-level directional bias.** — Overnight gaps capture liquidity shocks that are orthogonal to intraday price-volume correlation, providing a cleaner signal for the beta-neutral book.
2. **Implemented a dual-stage smoothing process using exponential weighted averages with different decay rates.** — This allows for faster response to new market information while suppressing noise, improving signal stability and reducing turnover costs.
3. **Added a volatility-of-volatility term based on Parkinson range dispersion to penalize unstable risk profiles.** — Incorporating structural volatility data helps the ranker differentiate between liquidity-driven moves and regime-based instability, reducing MDD.


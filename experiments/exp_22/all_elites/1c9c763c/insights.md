# Factor `1c9c763c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d6dca84c`; explore=`2ab1da82`; inspirations=`8fefb0b8`, `c021bc42`

## Why this mutation
I am combining the robust liquidity-adjusted momentum base from Parent 1 with the volatility-normalization and macro-tilt insights to create a more regime-aware and stable factor. By replacing the brittle raw Amihud with a smoother ZSCORE and adding a USDRUB macro-conditioning, I expect the factor to handle market regime shifts better while maintaining structural alpha.

## Insights used
- [strategy_mutation][beneficial][medium]: The Amihud-based liquidity adjustment is a strong component. Try replacing the linear ratio with a cross-sectional ZSCORE to normalize the impact of outlier illiquid stocks on the momentum signal.
- [strategy_mutation][beneficial][low]: Introduce a macro-conditioned tilt by multiplying the final factor by the trend of USDRUB over 20 days. This exploits the relationship between liquidity and local market FX context.
- [strategy_mutation][fragile][high]: The negative martin_recency (-2.257) suggests poor tail-risk management. Incorporate a volatility-scaling mechanism (e.g., dividing by TS_STD of returns) to dampen signals during high-volatility periods.

## Concrete changes from the parent
1. **Normalized the liquidity adjustment using cross-sectional ZSCORE and volatility-scaling.** — Replacing the raw ratio with a normalized ZSCORE mitigates outliers that previously caused spikes in signal turnover, while volatility scaling dampens exposure during regimes of high market uncertainty.
2. **Integrated a macro-conditioned tilt using 20-day USDRUB trend.** — Interacting the momentum signal with the USDRUB trend allows the strategy to capture alpha that correlates with local currency fluctuations, providing a structural tailwind that simple momentum lacks.


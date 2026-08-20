# Factor `3c0083b5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`10e6b45d`; explore=`e6364f23`; inspirations=`daebda2b`, `ccdaa1c7`

## Why this mutation
I am replacing the fixed 250-day beta estimation with a more responsive 60-day window to better handle idiosyncratic risk and volatility-regime shifts, as indicated by the fragile Martin recency metric. Simultaneously, I am integrating an Amihud-based liquidity filter—normalizing turnover by volume—to dampen noise-driven trading and reduce the overall signal crossover with canonical momentum, directly addressing the high style correlation.

## Insights used
- [strategy_mutation][harmful][high]: Factor autocorrelation is 0.971, indicating extreme stickiness. While this lowers costs, it limits exploitability of recent market dynamics. Introduce a time-varying volatility component to adjust signal responsiveness dynamically.
- [policy_bias_optimization][fragile][medium]: The 252-day beta estimation is too long for a fast-moving market. Shift to a shorter, 60-day rolling REGBETA to better isolate idiosyncratic residuals in volatile environments.
- [mechanism_diversification][neutral][medium]: The current mechanism relies on price-range (high-low) and volume interaction. Integrate an Amihud liquidity proxy to capture microstructure risk, which currently contributes little to the signal structure.

## Concrete changes from the parent
1. **Shortened beta neutralization window from 250 to 60 days to improve idiosyncratic signal responsiveness.** — Longer windows struggle to adapt to volatile regime shifts in the MOEX. A 60-day window provides a better balance between estimation stability and tracking current market-linkage dynamics.
2. **Integrated an Amihud-style liquidity pressure adjustment by incorporating absolute daily returns scaled by ruble turnover.** — This diversification captures microstructure friction that price-volume interactions alone miss, reducing signal correlation with simple momentum and improving the robustness of the cross-section.


# Factor `83ba8b37` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6d9182ad`; explore=`1322845a`; inspirations=`742f8149`, `76c21ba3`

## Why this mutation
The parent program suffers from high turnover and noise-sensitive microstructure components. By increasing EMA windows and introducing a robust macro-context (BRENT correlation) to augment the existing USDRUB trend, I reduce churn while strengthening the regime-awareness of the signal.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][fragile][medium]

## Concrete changes from the parent
1. **Increased EMA and trend window lengths from 60/120 to 126/252.** — Longer windows smooth out high-frequency noise and significantly reduce signal turnover, addressing the high turnover penalty seen in historical metrics.
2. **Integrated BRENT crude oil price trend as a secondary macro-regime indicator.** — Diversifying beyond USDRUB captures the commodity-linked nature of the MOEX index better, stabilizing cross-sectional signals across different economic regimes.
3. **Replaced additive signal dampening with multiplicative regime-weighted scaling.** — Multiplicative scaling is more robust than additive dampening, preventing the denominator from creating extreme signal outliers in moderate volatility environments.


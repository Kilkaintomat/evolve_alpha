# Factor `a43503af` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`309389b7`; explore=`15127cf0`; inspirations=`6f4c00a1`, `41dca9fd`

## Why this mutation
Combined the robust volume-flow anomaly (suggested by strategy_mutation insight) with the structure of the high-performing price-pressure signal. Introduced a longer-horizon EMA to address the signal_decay and turnover_optimization issues identified in the lineage, while using ZSCORE for cross-sectional stability.

## Insights used
- signal_decay
- turnover_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced short-term Delta-based volatility with a longer-horizon (40-bar) EMA decay of volume-price correlation.** — This change shifts the factor from a noisy, fast-reversal mechanism to a momentum-persistent flow anomaly, directly targeting the high turnover and low decay horizon issues observed in previous generations.
2. **Implemented a volume-flow anomaly by correlating returns with turnover, normalized by Parkinson range volatility.** — Using volume-flow intensity provides a structural reason for price movement that is more persistent than mere price-VWAP deviations, improving the signal-to-noise ratio in the beta-neutral book.


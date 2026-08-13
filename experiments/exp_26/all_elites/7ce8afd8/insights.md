# Factor `7ce8afd8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ac2d905b`; explore=`e2a0bd09`; inspirations=`524e89a1`, `f9df3cc0`

## Why this mutation
I am combining the structural robustness of microstructure liquidity indicators with a regime-aware macro tilt. By replacing noisy price-interaction with a VWAP-close pressure metric and smoothing it with a rolling decay, I expect to improve signal persistence and reduce the turnover regularizer's impact, directly addressing the low Martin ratio and high turnover.

## Insights used
- mechanism_design
- strategy_mutation
- price_volume_interplay

## Concrete changes from the parent
1. **Implemented a volume-weighted price pressure indicator (close vs VWAP) smoothed by a decay-linear rolling window.** — Moving from raw return-based momentum to volume-conditioned price deviations captures microstructure frictions that are less style-correlated, improving signal robustness while the decay filter reduces unnecessary churn.
2. **Incorporated a macro-regime conditioning factor using the trend of USDRUB.** — Integrating exogenous macro context (USDRUB) allows the signal to flip signs or amplify depending on market regime, helping to stabilize performance during tail events and improving the Martin ratio.


# Factor `d67805fa` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f6836517`; explore=`f9431550`; inspirations=`e7482ed0`, `6e5e3a56`

## Why this mutation
I replaced the failed microstructure divergence signal with a robust idiosyncratic trend-flow interaction, utilizing Parkinson volatility and correlation-based flow proxies to capture structural anomalies. To address high turnover and poor signal persistence, I implemented a consolidated 126-bar smoothing cycle, ensuring alignment with the required low-churn structural targets.

## Insights used
- turnover_optimization
- strategy_mutation
- constraint_tuning

## Concrete changes from the parent
1. **Replaced price/VWAP divergence signal with a composite of path-quality and flow-correlation.** — The previous signal had vanishing RankIC; by using return-volume correlation and risk-adjusted return dispersion, we capture institutional flow dynamics and trend strength, which are more persistent structural signals.
2. **Unified all temporal smoothing windows to a consistent 126-bar constraint.** — Aligning windows to 126-bar cycles synchronizes the signal components, eliminating phase mismatch and forcing the factor to operate on a time horizon consistent with low-churn, high-conviction structural anomalies.
3. **Introduced Parkinson volatility for regime-dependent scaling.** — Scaling by Parkinson volatility prevents high-volatility names from dominating the cross-section, which mitigates drawdown risk and improves the beta-neutral book's stability.


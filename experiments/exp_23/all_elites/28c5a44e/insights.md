# Factor `28c5a44e` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`c91978df`; explore=`b1c7bf58`; inspirations=`e6e8cf89`, `7d3c4c32`

## Why this mutation
I am combining the structural robustness of Parkinson-range vol-regime filters with a more stable, idiosyncratic microstructure signal based on high-low skew, as suggested by the program insights. By extending the decay windows and synchronizing the estimation horizons with the 40-bar decay, I expect to reduce signal turnover and improve Martin ratio consistency.

## Insights used
- strategy_mutation: Style overlap is excessive (style_max_corr=0.908). Current momentum-based mechanism is saturated. Mutation should shift from residual momentum to idiosyncratic microstructure anomalies like Amihud-shock intensity or high-low range skewness.
- turnover_optimization: Factor turnover is high (signal_turnover_ann=56.0) relative to benchmarks. The signal relies on fast microstructure (vwap_divergence, micro_gap). Use stronger decay or lower-frequency indicators to improve RankICIR and reduce turnover costs.
- parameter_tuning: Beta estimation (60 bars) vs Momentum decay (250 bars) creates a mismatch in horizon scale. Synchronize the estimation and signal windows to align with the observed 40-bar information decay horizon.

## Concrete changes from the parent
1. **Synchronized decay and estimation windows to a consistent 40-bar horizon.** — Aligning the momentum residual decay and beta estimation windows (both to 40) reduces signal noise caused by phase mismatches between the two components, likely improving the information horizon.
2. **Replaced high-churn microstructure components with a Parkinson-based range skewness metric.** — Parkinson range skewness captures market stress and regime changes more robustly than raw VWAP divergence, reducing sensitivity to execution-heavy, high-turnover signals.


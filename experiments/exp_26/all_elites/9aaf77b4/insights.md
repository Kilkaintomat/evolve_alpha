# Factor `9aaf77b4` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`41b2adb7`; explore=`6f52c78b`; inspirations=`a9bdc3aa`, `a6e03cea`

## Why this mutation
The signal suffered from excessive turnover and noise due to aggressive macro-gating and short-term volatility scaling. I replaced the noisy macro-gate with a persistent microstructure-based volume-price divergence mechanism and introduced a robust adaptive beta filter to improve idiosyncratic alpha capture while reducing churn.

## Insights used
- strategy_mutation
- policy_bias_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced high-frequency macro-regime gating with a robust microstructure volume-price divergence signal.** — Previous experiments with USDRUB macro-gates introduced noise rather than predictive intelligence. Volume-price divergence (using VWAP vs. Close) better captures microstructure pressure, which is a structural anomaly that persists across regimes.
2. **Replaced aggressive Parkinson volatility scaling with a smoothed, longer-term liquidity penalty.** — Aggressive local volatility scaling caused signal blow-ups during transient spikes. A longer-term liquidity-based penalty (Amihud) provides more stable ranking and reduces the turnover regularizer penalty.


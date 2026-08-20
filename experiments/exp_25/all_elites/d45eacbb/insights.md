# Factor `d45eacbb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1d7473c6`; explore=`25e417e8`; inspirations=`8253c0c7`, `cdcd9f3e`

## Why this mutation
I am introducing a volatility-weighted macro-trend and Amihud-based liquidity filtering to improve the signal's structural durability. By replacing rigid fixed-window parameters with more adaptive normalization (Parkinson volatility and relative liquidity), I anticipate a reduction in turnover penalties while maintaining the core institutional liquidity signal.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [new_mechanism]

## Concrete changes from the parent
1. **Implemented volatility-weighted macro-trend interaction using Parkinson range volatility for regime normalization.** — Normalizing the macro trend by local volatility ensures the signal reacts more strongly during stable market regimes, preventing noisy currency fluctuations from dominating the alpha during high-volatility spikes.
2. **Integrated Amihud illiquidity as a cross-sectional filter to bias ranking toward more liquid, less impact-heavy securities.** — By penalizing names with high return-to-value impact, we prioritize institutional liquidity, directly improving the selection_pnl and reducing execution friction in the long-only book.
3. **Expanded EMA lookback windows for volume shocks to prioritize long-term stability and reduce churn.** — Increasing the lookback window for volume shocks reduces the signal's sensitivity to transient daily noise, which lower the signal_turnover_ann and optimizes against the turnover regularizer.


# Factor `8f0f07cf` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`8905b1ba`; explore=`49b30c7e`; inspirations=`1870ab1e`, `abbe9ffa`

## Why this mutation
I am combining the liquidity-dampening mechanics of Parent 1 with the regime-adaptive macro logic of Parent 2, while pruning overly-long 120-day windows to address the observed IC decay horizon issues. The change adds a volatility-scaled momentum engine with shorter-term memory to improve responsiveness without sacrificing position stability.

## Insights used
- The signal turnover is high (64.2 annual), dragging on fitness via turnover_reg. The factor autocorrelation (0.825) suggests excessive churn. Add a DECAYLINEAR or stronger EMA on the raw_signal before final ranking to stabilize positions.
- Shorten trend calculation windows to 60-90 days to align with the observed information decay.
- Add a measure of 'price pressure' by comparing current close to 20d vwap.

## Concrete changes from the parent
1. **Simplified trend windows to 60 days to align with information decay and implemented a volatility-norm mechanism using 20-day Parkinson range.** — Longer windows (120d) caused sluggish performance and lower IC; 60d better captures the observed decay horizon of ~36 bars.
2. **Integrated a 20-day VWAP deviation signal to measure intraday price pressure and microstructure imbalance.** — This provides a non-momentum source of alpha, complementing trend signals and improving factor diversity.
3. **Applied a 10-bar DECAYLINEAR smoothing to the final combined signal rank.** — This stabilizes the cross-sectional ordering and reduces the turnover penalty, directly addressing the high churn observed in the parent.


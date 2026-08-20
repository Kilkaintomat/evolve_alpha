# Factor `23ee227e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3a2d0cf8`; explore=`79e71138`; inspirations=`deddb5cc`, `29f24b2b`

## Why this mutation
The previous mechanism suffered from high turnover due to short horizons and linear noise-sensitive scaling. I have introduced a smoother, decay-based signal with a dynamic volatility-scaled volume-interplay mechanism, aiming to dampen rank churn and improve the information horizon.

## Insights used
- [strategy_mutation][harmful][high]: Current IMAX60 factor is highly persistent (autocorr 0.944), causing high turnover-related cost regularizer (0.085 subtracted). Reduce persistent signal bias by introducing faster-moving components or mean-reversion logic.
- [turnover_optimization][rigid][high]: Factor autocorrelation (0.789) is too low, causing high turnover (118.9) and regularizer penalties (0.297). Use DECAYLINEAR or longer EMA windows to stabilize rankings and reduce execution costs.
- [mechanism_design][beneficial][medium]: Intraday component (c-o)/o is weak. Replace with micro-structure metrics like Parkinson range (high/low) or Amihud illiquidity to capture volatility-based risk premia.

## Concrete changes from the parent
1. **Replaced high-frequency ZSCORE-based momentum with a DECAYLINEAR-smoothed volume-interplay signal.** — Using DECAYLINEAR (60-day) provides a more stable, time-weighted signal than simple ZSCORE, reducing the high signal turnover observed in previous iterations while maintaining responsiveness to recent volume-price patterns.
2. **Integrated a liquidity-weighted Parkinson range volatility measure.** — Replacing simple intraday returns with a volume-scaled Parkinson range (high/low) better captures microstructure risk and volatility premia, which aligns with the goal of improving selection PnL by focusing on less crowded, liquidity-sensitive signals.


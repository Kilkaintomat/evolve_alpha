# Factor `123b7703` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`5a782c31`; explore=`2ca0f34e`; inspirations=`38f1218d`, `d6cda5f1`

## Why this mutation
I am combining the microstructure-focused spread proxy with a more robust, regime-adaptive liquidity gate and volatility mechanism to improve style independence and reduce turnover. By shifting towards exogenous macro-conditional gates, this mechanism stabilizes the RankIC across regimes while addressing the crowding in the momentum niche.

## Insights used
- The factor relies heavily on residual momentum and liquidity scaling. The high style_max_corr (0.773) confirms it operates in the momentum/liquidity niche, potentially crowding out unique alpha.
- Factor signal_turnover_ann is 65.8, high for a slow signal (autocorr 0.941). The regularizer penalty (0.165) reduces fitness significantly. Reduce sensitivity of the components to lower churn.
- The amihud_rel gate is currently static. Replace the 252-day quantile with a shorter, more responsive window (e.g., 60-day) to better filter out names undergoing rapid liquidity decay.

## Concrete changes from the parent
1. **Implemented a regime-adaptive liquidity gate using a 60-day window for quantile estimation and a sigmoid-based intensity scaling.** — Moving from a 252-day to a 60-day window enables the gate to respond faster to liquidity regime shifts, while the sigmoid function ensures that the signal transition is continuous, which reduces artificial churn.
2. **Replaced the Parkinson-ZSCORE clipping with a non-linear inverse volatility regime-gate.** — Non-linear scaling of volatility regimes dampens noise more effectively during high-volatility, low-alpha periods, protecting the book from drawdowns that are often caused by volatility clusters.


# Factor `97245536` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`495e4c36`; explore=`7d4c0ba1`; inspirations=`9dad45b2`, `ed9ef467`

## Why this mutation
This mutation targets the excessive signal lag and poor Martin recency of the parent by introducing a volatility-adaptive EMA window and a microstructure-based friction term. By replacing the static 20-day EMA with a volatility-scaled filter and incorporating Corwin-Schultz spread, we aim to improve signal persistence and reduce noise-driven turnover.

## Insights used
- strategy_mutation: Introduce a path-quality check. Current martin_recency (-1.88) is poor despite net PnL. Integrate a volatility-scaling term like TS_STD or Parkinson range to penalize high-volatility, low-conviction regimes.
- strategy_mutation: Leverage microstructure by adding a Corwin-Schultz spread estimator derived from high/low prices. This can replace or augment the liquidity gate to provide a cleaner cost-avoidance signal.
- strategy_mutation: The signal_turnover_ann is high. Replace the 12-day EMA with a more robust filter like a median-based TS_MEAN or a constrained ZSCORE-based rank filter to reduce churn while maintaining signal strength.

## Concrete changes from the parent
1. **Implemented a volatility-adaptive smoothing mechanism; replaced static EMA with a dynamic filter scaled by the inverse of rolling Parkinson volatility.** — Static smoothing windows often fail during regime shifts. By scaling the filter persistence based on realized volatility, the signal becomes more responsive in low-noise environments and more stable during high-volatility stress.
2. **Integrated a Corwin-Schultz spread estimator as a microstructure-based liquidity penalty.** — Standard liquidity gates (based solely on volume) often miss intraday microstructure stress. The Corwin-Schultz estimator provides a more direct measure of trading friction, allowing for better cost optimization in the ranking.


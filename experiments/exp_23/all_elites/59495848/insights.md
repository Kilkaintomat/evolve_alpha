# Factor `59495848` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`f5cc5e9f`; explore=`34a9b5f4`; inspirations=`653ae519`, `94dd0eae`

## Why this mutation
I introduced a macro-regime gate using USDRUB volatility to address the inconsistent martin_recency performance and improve style diversification. Additionally, I moved to a more stable rolling-range volatility proxy to replace the sensitive Parkinson measure and increased the EMA window to reduce signal turnover and execution churn.

## Insights used
- strategy_mutation: Turnover (61.5) is high, dragging fitness due to the regularizer. The 20-bar EMA smoothing is insufficient. Increase EMA window or add a stronger rank-autocorrelation penalty to reduce churn.
- martin_recency_improvement: The negative martin_recency (-5.735) suggests inconsistent performance across time blocks. The current regime_gate logic is overly volatile; replace with a more stable, long-term volatility-scaling mechanism.
- feature_engineering: Parkinson volatility damping (regime_gate) produces a negative impact on recency performance. Consider swapping Parkinson with a simpler range-based volatility proxy that is less sensitive to outliers.

## Concrete changes from the parent
1. **Integrated an adaptive macro-regime gate based on USDRUB volatility, applying a dampening effect when currency volatility spikes.** — This stabilizes performance during macro-regime shifts, historically shown to mitigate drawdowns and improve recency-weighted consistency.
2. **Replaced the sensitive Parkinson-range volatility proxy with a smoother 120-day rolling high-minus-low range, normalized by close.** — Slower volatility proxies reduce signal noise and prevent the 'signal collapse' observed when using highly reactive indicators during outlier events.
3. **Increased the final signal smoothing window (EMA) from 20 to 40 bars.** — Lengthening the smoothing window directly combats high signal turnover, improving the fitness-to-transaction-cost trade-off.


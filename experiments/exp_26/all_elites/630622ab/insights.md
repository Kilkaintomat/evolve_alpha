# Factor `630622ab` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a1ae36e8`; explore=`9879e883`; inspirations=`2b706ae9`, `4a5feb5b`

## Why this mutation
The mutation addresses high turnover by replacing the volatile Corwin-Schultz spread with a more stable, rank-based relative liquidity measure (Amihud) and introducing a DECAYLINEAR smoothing window to reduce signal churn. By incorporating a trend-following regime filter, we stabilize signals during market stress to improve the Martin recency ratio.

## Insights used
- High turnover (147.3 annual) limits fitness. The factor is too sensitive to transient microstructure noise.
- Martin recency is poor (-2.553), suggesting performance is not robust across time regimes.
- Replace the simple EMA(60) in gap_signal with a DECAYLINEAR to give more weight to recent information

## Concrete changes from the parent
1. **Replaced the volatile Corwin-Schultz spread component with a more robust, rank-based Amihud-style liquidity measure (abs(ret)/value).** — Corwin-Schultz is notoriously noisy and prone to outliers; replacing it with a standardized Amihud measure improves signal stability and aligns better with liquidity-based anomaly targets.
2. **Increased signal smoothing from static EMA to DECAYLINEAR(120) and introduced dynamic regime-gating via USDRUB trends.** — DECAYLINEAR(120) reduces signal churn by enforcing a longer memory, while regime-gating anchors the alpha to stable macroeconomic trends, addressing the poor recency-weighted performance.


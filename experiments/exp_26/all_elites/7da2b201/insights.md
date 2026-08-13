# Factor `7da2b201` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6c795dbf`; explore=`a50f7119`; inspirations=`217c065a`, `0381dada`

## Why this mutation
The current strategy suffers from excessive turnover and insufficient signal persistence, as seen in the high signal_turnover_ann and short IC decay horizon. By extending the momentum window and incorporating an overnight-intraday decomposition, I aim to create a more robust signal that captures both structural persistence and short-term microstructure movements while reducing churn.

## Insights used
- [turnover_optimization][harmful][high]
- [strategy_mutation][beneficial][high]
- [signal_decay][beneficial][medium]

## Concrete changes from the parent
1. **Increased momentum window from 40 to 120 days to improve persistence and decrease rank churn.** — Longer windows (120d) smooth out noisy daily returns, leading to lower turnover regularizer impact while maintaining structural trend information.
2. **Added an overnight gap component (open/previous close) decomposed from daily returns.** — Overnight price action represents a distinct source of liquidity-driven information that is often uncorrelated with intraday momentum, improving the signal-to-noise ratio.
3. **Switched from power-scaling to a standardized Z-score gating for volatility filters.** — Standardized gating via Z-scores provides a more robust cross-sectional normalization compared to heuristic powers, reducing the risk of extreme outlier suppression.


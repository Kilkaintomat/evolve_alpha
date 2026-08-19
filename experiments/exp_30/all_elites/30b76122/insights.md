# Factor `30b76122` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9f51479c`; explore=`66b503d3`; inspirations=`083fe757`, `214b20ca`

## Why this mutation
The signal turnover is currently high relative to target levels. By extending the decay window and introducing a volatility-normalized overnight gap, the factor will better capture microstructure anomalies while reducing noise-driven churn.

## Insights used
- strategy_mutation [beneficial] [high]: Factor turnover is excessive (77.4 vs <10 target). The decay_linear window (60) is too short for a low-churn signal. Increase the decay window significantly to 120-250 to stabilize ranking.
- strategy_mutation [beneficial] [medium]: The overnight gap signal uses simple division. Consider using a volatility-normalized overnight return (gap / TS_STD(gap, 20)) to prevent noisy gaps in low-liquidity stocks from dominating the signal.

## Concrete changes from the parent
1. **Increased decay window for signal smoothing from 60 to 200 bars.** — Extending the smoothing window suppresses noise and reduces rank turnover, which is critical for lowering the turnover penalty and improving the overall fitness of low-churn signals.
2. **Normalized the overnight gap using a 20-bar rolling volatility of returns.** — Standardizing the jump-risk signal by recent volatility ensures that stocks with naturally high variance do not disproportionately drive the factor, improving rank stability and reducing reliance on volatile outliers.


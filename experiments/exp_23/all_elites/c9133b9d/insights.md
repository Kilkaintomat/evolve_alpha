# Factor `c9133b9d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`42d2b8a1`; explore=`e1c40b14`; inspirations=`6b0a8eb3`, `3ca67649`

## Why this mutation
This mutation preserves the robust microstructure spread and macro-regime filtering while addressing style overcrowding through a new volatility-weighted rank-based alpha component. By replacing long-window momentum with a shorter-window idiosyncratic trend and introducing Amihud liquidity adjustment, we aim to reduce style correlation while enhancing responsiveness to recent PnL degradation.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_innovation][beneficial][high]
- [turnover_optimization][beneficial][low]

## Concrete changes from the parent
1. **Integrated Amihud illiquidity filter (abs(ret)/value) to adjust signal conviction based on liquidity costs.** — This mechanism captures the liquidity risk premium, targeting the cross-sectional illiquidity anomaly to filter out less stable names, improving RankIC and diversifying the alpha source.
2. **Replaced the 250-bar momentum with a 90-bar idiosyncratic residual momentum trend.** — Shortening the trend lookback window addresses the performance degradation identified in martin_recency metrics, ensuring the signal remains relevant to recent market conditions while maintaining beta-neutrality.
3. **Switched from final ZSCORE to pure cross-sectional RANK to reduce turnover and normalize signal magnitude.** — Pure ranking handles outlier dispersion better than ZSCORE in long-only book construction, helping to manage signal turnover without relying on heavy smoothing that can delay alpha expression.


# Factor `9da8676b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e44ff79b`; explore=`df34f8e3`; inspirations=`2b6d91ef`, `70cab768`

## Why this mutation
I am correcting the inverse signal sign identified in the RankIC and implementing a robust 60-day range-based volatility normalization to stabilize the signal. This approach combines the beneficial microstructure signals (VWAP pressure, overnight gaps) with a long-term liquidity filter and slower decay to address the turnover and performance issues.

## Insights used
- [strategy_mutation][beneficial][high]: The signal has negative RankIC (-0.0147) and negative ICIR, indicating the current logic (pressure + gap) is inversely correlated with future returns. Flip the sign of the raw_signal to capture potential alpha.
- [threshold_tuning][harmful][medium]: The overnight gap normalization (norm_gap) utilizes a 20-day volatility window. This window is too short, causing unstable signal spikes. Extend to 60-120 days to improve robustness.
- [turnover_optimization][harmful][high]: Signal turnover is 36.9, significantly higher than the 10x target for slow factors. The 60-bar DECAYLINEAR is insufficient. Increase the smoothing window or use a more persistent liquidity filter.

## Concrete changes from the parent
1. **Inverted the raw signal sign and standardized the volatility normalization window.** — The original signal had negative RankIC, indicating the logic was inverted; flipping the sign directly targets the observed alpha. Extending the volatility window for normalization improves signal stability during periods of market stress.
2. **Increased signal smoothing and liquidity filter persistence.** — Expanding the DECAYLINEAR window from 60 to 90 bars and using a 60-day moving average for the liquidity filter significantly reduces signal churn, helping to drag turnover closer to the 10x target and lowering execution costs.


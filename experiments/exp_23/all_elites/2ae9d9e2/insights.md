# Factor `2ae9d9e2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5442f4cd`; explore=`ed5b6142`; inspirations=`f39c5d53`, `9ac28948`

## Why this mutation
The current alpha exhibits high autocorrelation and high signal turnover, suggesting that the EMA smoothing is misaligned with the information decay. By reducing the smoothing window and introducing an overnight market-gap condition, I aim to improve signal responsiveness and better capture regime-dependent mean reversion.

## Insights used
- turnover_reduction
- strategy_mutation

## Concrete changes from the parent
1. **Adjusted the EMA smoothing window for final signal aggregation from 6 to 4 bars.** — Reducing the EMA lookback improves signal reactivity to recent market information, which is critical given the 40-bar decay horizon and high autocorrelation, helping to align the signal with the actual information path.
2. **Added an overnight market return condition to the gap_alpha signal weighting.** — Conditioning the gap mean-reversion on the market-wide overnight trend (IMOEX gap) allows the factor to filter out noise during directional macro moves, capturing idiosyncratic mean reversion more effectively.


# Factor `c7981c65` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a2c789b9`; explore=`f5f70a89`; inspirations=`b9e1567e`, `93006e8d`

## Why this mutation
I am addressing the extreme turnover (1057.3) by replacing the brittle 5-bar liquidity filter with a robust 60-bar median Amihud-style liquidity scaler, and extending the signal smoothing window to 60 bars. These changes preserve the high-alpha microstructure reversal mechanism identified in the exploration parent while drastically reducing transaction costs.

## Insights used
- [turnover_optimization][harmful][high]
- [liquidity_normalization][fragile][medium]
- [mechanism_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced the volatile 5-bar rolling mean volume filter with a stable 60-bar rolling median Amihud-style liquidity scaler.** — The original filter was too sensitive to intraday noise, causing excessive trading. A 60-bar median ensures liquidity estimates are robust across regimes, improving factor stability.
2. **Increased signal decay window from 10 to 60 bars.** — The 10-bar window was insufficient for the chosen alpha, leading to high turnover. A 60-bar window balances responsiveness to microstructure mean-reversion with the need for lower transaction costs.


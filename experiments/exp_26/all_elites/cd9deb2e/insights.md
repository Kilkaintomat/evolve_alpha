# Factor `cd9deb2e` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`fbb84f6c`; explore=`833eb758`; inspirations=`e5e9106d`, `ee04ec45`

## Why this mutation
This mutation introduces a 'VWAP-pressure' mechanism to capture intraday mean-reversion, complementing the existing overnight gap drift. By combining these with a liquidity-aware normalization (using 60-day median value), we address the high signal turnover and poor RankIC consistency seen in previous rounds.

## Insights used
- strategy_mutation
- risk_adjustment
- strategy_innovation

## Concrete changes from the parent
1. **Integrated VWAP-divergence (Close/VWAP) to capture intraday mean-reversion pressure.** — Divergence between the close price and the volume-weighted average price provides a robust signal for short-term mean reversion, independent of the daily drift captured by overnight gaps.
2. **Switched from a 20-bar to 60-bar median value for liquidity normalization.** — Using a longer-term median for liquidity scaling reduces noise in low-volume stocks, improving signal stability and reducing extreme factor values that trigger high turnover.


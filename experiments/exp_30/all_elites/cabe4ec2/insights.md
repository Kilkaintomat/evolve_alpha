# Factor `cabe4ec2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57160801`; explore=`ee04f8aa`; inspirations=`88afc093`, `e01d99ff`

## Why this mutation
The previous implementation suffered from excessive signal turnover and a near-zero RankIC. I replaced the naive additive momentum with a liquidity-conditioned, residualized return metric and introduced a longer-term decay-weighted filter to stabilize the signal and reduce turnover.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [mechanism_expansion]

## Concrete changes from the parent
1. **Implemented residualized momentum and liquidity-adjusted scaling.** — Residualizing returns (using beta-neutralization) removes broad market noise. Scaling by the inverse of the Amihud liquidity measure prioritizes assets where price movements are more likely to reflect genuine information rather than idiosyncratic liquidity shocks.
2. **Replaced short-window additive summation with a decay-weighted (DECAYLINEAR) moving average.** — Previous implementations used simple 10-bar sums which were too sensitive to daily noise, leading to high turnover. A DECAYLINEAR filter provides a smoother decay, which improves signal persistence (information decay horizon) and lowers transaction costs.


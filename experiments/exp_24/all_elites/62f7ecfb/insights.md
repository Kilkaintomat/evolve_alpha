# Factor `62f7ecfb` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`0ce8174a`; explore=`8c1a9881`; inspirations=`19db83bc`, `e083dec7`

## Why this mutation
I am introducing a liquidity-adjusted scaling mechanism and replacing the brittle standard deviation dampener with a Parkinson-volatility-normalized volatility term structure. This combination addresses the high-turnover/high-drawdown profile identified in the lineage, leveraging both the beneficial liquidity mechanism insight and the fragile risk-adjustment insight.

## Insights used
- new_mechanism
- risk_adjustment
- turnover_optimization

## Concrete changes from the parent
1. **Introduced liquidity-adjusted scaling using turnover, specifically `SCALE(value / volume)` as a proxy for trade size friction.** — High trade sizes relative to volume often indicate execution friction and potential liquidity shocks; scaling the signal by this friction helps avoid names where high costs erode alpha.
2. **Replaced the return-std volatility dampener with a Parkinson-range-volatility-based term structure dampener.** — Standard deviation of returns is prone to noise and lags; the Parkinson ratio (20-day vs 60-day range volatility) captures shifts in intraday tail risk more responsively, improving the Martin ratio.


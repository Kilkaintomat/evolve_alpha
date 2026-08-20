# Factor `b100a6a9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9ac28948`; explore=`b49cf512`; inspirations=`e46f4fbc`, `ea667da2`

## Why this mutation
The current mechanism suffers from excessive smoothing (high autocorr) and stale momentum signals. I am introducing a more reactive momentum window, refining the regime-gating complexity to reduce noise, and implementing a market-liquidity beta to improve signal robustness.

## Insights used
- turnover_optimization[harmful][high]
- regime_tuning[rigid][medium]
- strategy_mutation[fragile][medium]

## Concrete changes from the parent
1. **Shortened momentum lookback from 40 to 20 days and replaced EMA/DECAY smoothing stack with a singular EMA(10) transformation.** — The 18.7-bar decay horizon suggests that long lookbacks were capturing stale information. A single 10-period EMA provides sufficient smoothing to keep turnover manageable while increasing sensitivity to regime shifts.
2. **Reduced regime gate sensitivity parameters (exp(5.0) -> exp(2.0)) and normalized volatility inputs.** — Overly aggressive gating (current factor_autocorr_raw=0.981) was suppressing valid alpha generation. Lowering the activation threshold allows more signal flow during periods of moderate volatility.


# Factor `4685c222` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`66b503d3`; explore=`214b20ca`; inspirations=`9f51479c`, `3957a3e1`

## Why this mutation
The parent program suffers from excessive turnover and reactive, noisy signals. I have introduced a significantly longer decay window to stabilize the signal and replaced the volatile Parkinson range with a more stable volume-weighted Amihud liquidity proxy to better filter out illiquid, high-cost names.

## Insights used
- [strategy_mutation][beneficial][high]: Factor turnover is excessive (77.4 vs <10 target). The decay_linear window (60) is too short for a low-churn signal. Increase the decay window significantly to 120-250 to stabilize ranking.
- [strategy_mutation][beneficial][medium]: Liquidity pressure (vwap/price) is a good mechanism but currently static. Introduce a dynamic interaction with volume-weighted turnover (turnover / TS_MEAN(turnover, 60)) to detect abnormal liquidity exhaustion.
- [strategy_mutation][beneficial][medium]: Consider using a volatility-normalized overnight return (gap / TS_STD(gap, 20)) to prevent noisy gaps in low-liquidity stocks from dominating the signal.

## Concrete changes from the parent
1. **Increased the decay_linear smoothing window from 60 to 250 bars to enforce a lower-churn, persistent cross-sectional ranking.** — High turnover (77.4) was penalizing fitness; a longer decay window forces the model to capture more persistent structural alpha while reducing execution costs.
2. **Replaced simple liquidity pressure with a dynamic interaction term: (vwap / price) * (turnover / TS_MEAN(turnover, 60)).** — This normalized liquidity exhaustion proxy better identifies regimes where price deviations are driven by temporary lack of liquidity rather than information, improving robustness.
3. **Normalized the overnight gap signal by its 20-bar rolling standard deviation to volatility-adjust the jump-risk reaction.** — This prevents idiosyncratic gaps in low-liquidity/high-volatility stocks from overwhelming the cross-sectional signal, leading to cleaner tail-ordering.


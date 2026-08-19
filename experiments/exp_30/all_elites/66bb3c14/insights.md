# Factor `66bb3c14` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`66b503d3`; explore=`891fe145`; inspirations=`9f51479c`, `3957a3e1`

## Why this mutation
The existing factor suffers from excessive signal turnover and a weak information horizon (decay horizon 3.6). I am replacing the simple overnight gap reversal with a more robust intraday microstructure signal: the interaction between intraday return volatility (Parkinson range) and liquidity-adjusted volume shocks, while using a shorter, more responsive decay window (20) to capture alpha before it dissipates.

## Insights used
- Factor turnover is excessive (77.4 vs <10 target). The decay_linear window (60) is too short for a low-churn signal. Increase the decay window significantly to 120-250 to stabilize ranking.
- The overnight gap signal uses simple division. Consider using a volatility-normalized overnight return (gap / TS_STD(gap, 20)) to prevent noisy gaps in low-liquidity stocks from dominating the signal.
- Liquidity pressure (vwap/price) is a good mechanism but currently static. Introduce a dynamic interaction with volume-weighted turnover (turnover / TS_MEAN(turnover, 60)) to detect abnormal liquidity exhaustion.

## Concrete changes from the parent
1. **Implemented a dynamic liquidity-volatility interaction model to replace the static gap-reversal.** — By normalizing overnight returns by short-term volatility and scaling them by abnormal volume, the model targets institutional price impacts rather than generic gaps, reducing noise and improving signal-to-cost ratio.
2. **Replaced the excessively long 90-bar DECAYLINEAR smoothing with a shorter 20-bar window.** — The previous smoothing was causing significant lag and signal decay before execution. A shorter window allows the signal to react faster to intraday microstructure shifts, improving recency and IC decay profiles.


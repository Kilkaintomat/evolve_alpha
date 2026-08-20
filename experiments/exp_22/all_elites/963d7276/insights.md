# Factor `963d7276` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`09e4f087`; explore=`fb0db57f`; inspirations=`92c58a5c`, `8549a8a1`

## Why this mutation
I am introducing a volatility-adjusted gap signal and an abnormal Amihud liquidity measure to enhance cross-sectional predictive power, while simultaneously shortening the decay horizon to improve market responsiveness. These changes specifically address the poor performance consistency and high turnover penalties identified in the evolution logs.

## Insights used
- strategy_mutation
- feature_engineering
- parameter_tuning

## Concrete changes from the parent
1. **Introduced volatility-adjusted gap signal (o/c.shift(1)-1)/TS_STD(ret, 20) and abnormal Amihud liquidity shock (Amihud/TS_MEAN(Amihud, 252)-1).** — Volatility adjustment controls for name-specific risk in the gap signal, while abnormal Amihud captures idiosyncratic liquidity shocks, both of which were flagged as missing components for better alpha extraction.
2. **Reduced decay linear window from 252 to 120 and smoothed regime weight using EMA(DELTA(log(usdrub), 252), 60).** — These changes improve responsiveness to market regime shifts and reduce the signal's information decay time, addressing the identified latency in the parent's trend signals.


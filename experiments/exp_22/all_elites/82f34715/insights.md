# Factor `82f34715` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e97b98d6`; explore=`37f183a2`; inspirations=`4d17db06`, `5883c1be`

## Why this mutation
I am introducing a regime-aware volatility-adjusted momentum signal to address the low RankIC and poor consistency of the parent. By incorporating a conditional liquidity gate and replacing static normalization with volatility-scaling, the factor becomes more adaptive to market regime shifts while maintaining lower turnover.

## Insights used
- Factor is too slow (autocorr 0.996) causing turnover regulation penalty. Lower the EMA(40) window to 10-20 to increase responsiveness and decouple from the over-weighted momentum regime.
- The Amihud liquidity gate (1-RANK(Amihud)) is static. Mutate to a conditional logic: flip the sign of the momentum signal in low-liquidity regimes to capture reversal effects common in illiquid names.
- Introduce overnight information by incorporating the gap (open/close) into the momentum component. Current usage of adj_close only masks intraday/overnight behavior, which is a structural alpha source.

## Concrete changes from the parent
1. **Implemented a regime-adaptive momentum signal using a conditional liquidity gate and volatility scaling.** — Replacing static linear components with adaptive gating allows the factor to capture mean reversion in illiquid regimes while maintaining momentum in liquid ones; this improves signal-to-noise ratio and reduces MDD.
2. **Integrated overnight gap information into the residual momentum signal.** — Overnight information is a distinct structural alpha source often missed by daily AdjClose momentum; incorporating it increases the factor's information density and responsiveness.

